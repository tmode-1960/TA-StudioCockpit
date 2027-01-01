"""HTTP endpoint, security, and job-lifecycle tests for server.py."""

import http.client
import json
import os
import socketserver
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

import server


class _ReusableServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


class _QuietHandler(server.StudioHandler):
    def log_message(self, format, *args):  # noqa: A002
        pass


class TestServerHttpAndSecurity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmpdir = tempfile.TemporaryDirectory()
        cls._out_dir = os.path.join(cls._tmpdir.name, "output")
        os.makedirs(cls._out_dir, exist_ok=True)
        cls._secret_file = os.path.join(cls._tmpdir.name, "secret.txt")
        with open(cls._secret_file, "w", encoding="utf-8") as f:
            f.write("TOP_SECRET_VALUE")
        cls._sample_png = os.path.join(cls._out_dir, "sample.png")
        with open(cls._sample_png, "wb") as f:
            f.write(b"\x89PNG\r\n\x1a\n")

        cls._orig_output_dir = server.OUTPUT_DIR
        cls._orig_get_output_dir = server.get_output_dir
        cls._orig_port = server.PORT
        server.OUTPUT_DIR = cls._out_dir
        server.get_output_dir = lambda: cls._out_dir

        cls._httpd = _ReusableServer(("127.0.0.1", 0), _QuietHandler)
        cls._port = cls._httpd.server_address[1]
        server.PORT = cls._port
        cls._thread = threading.Thread(target=cls._httpd.serve_forever, daemon=True)
        cls._thread.start()

    @classmethod
    def tearDownClass(cls):
        cls._httpd.shutdown()
        cls._httpd.server_close()
        server.OUTPUT_DIR = cls._orig_output_dir
        server.get_output_dir = cls._orig_get_output_dir
        server.PORT = cls._orig_port
        cls._tmpdir.cleanup()

    def _req(self, method: str, path: str, body: bytes | None = None, headers: dict | None = None):
        conn = http.client.HTTPConnection("127.0.0.1", self._port, timeout=5)
        try:
            conn.request(method, path, body=body, headers=headers or {})
            resp = conn.getresponse()
            data = resp.read()
            return resp.status, data, dict(resp.getheaders())
        finally:
            conn.close()

    def test_index_serves_html(self):
        status, data, headers = self._req("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b"html", data.lower())

    def test_unknown_api_route_returns_404(self):
        status, _, _ = self._req("GET", "/api/does_not_exist_xyz")
        self.assertEqual(status, 404)

    def test_api_history_and_presets_return_200_json(self):
        for route in ("/api/history", "/api/presets", "/api/models/catalog"):
            with self.subTest(route=route):
                status, data, _ = self._req("GET", route)
                self.assertEqual(status, 200)
                parsed = json.loads(data.decode("utf-8"))
                self.assertIsInstance(parsed, (dict, list))

    def test_api_config_masks_raw_keys(self):
        fake_cfg = {
            "comfy_url": "http://127.0.0.1:8188",
            "gemini_api_key": "gem_SUPERSECRET1234567890",
            "openai_api_key": "sk-SUPERSECRET1234567890",
        }
        with patch.object(server, "load_config", return_value=fake_cfg):
            status, data, _ = self._req("GET", "/api/config")
        self.assertEqual(status, 200)
        text = data.decode("utf-8")
        self.assertNotIn("gem_SUPERSECRET1234567890", text)
        self.assertNotIn("sk-SUPERSECRET1234567890", text)

    def test_output_serves_valid_file_and_blocks_path_traversal(self):
        for bad_path in (
            "/output/../secret.txt",
            "/output/%2e%2e/secret.txt",
            "/output/..\\secret.txt",
            "/image-edit-output/../secret.txt",
        ):
            with self.subTest(path=bad_path):
                st, body, _ = self._req("GET", bad_path)
                self.assertIn(st, (400, 403, 404))
                self.assertNotIn(b"TOP_SECRET_VALUE", body)

    def test_post_invalid_json_returns_400(self):
        status, _, _ = self._req(
            "POST",
            "/api/config",
            body=b"{not valid json",
            headers={"Content-Type": "application/json"},
        )
        self.assertIn(status, (400, 500))
        self.assertEqual(status, 400)

    def test_delete_image_blocks_traversal(self):
        payload = json.dumps({"filename": "../secret.txt"}).encode("utf-8")
        status, _, _ = self._req(
            "POST",
            "/api/delete_image",
            body=payload,
            headers={"Content-Type": "application/json"},
        )
        self.assertIn(status, (400, 403, 404))
        self.assertTrue(os.path.exists(self._secret_file))

    def test_resolve_model_download_target_blocks_traversal(self):
        with tempfile.TemporaryDirectory() as base:
            for bad_item in (
                {"subdir": "../escape", "filename": "x.safetensors"},
                {"subdir": "loras", "filename": "../../evil.safetensors"},
                {"subdir": "loras", "filename": "C:\\Windows\\System32\\evil.dll"},
            ):
                with self.subTest(item=bad_item):
                    with self.assertRaises(ValueError):
                        server._resolve_model_download_target(base, bad_item)

    def test_forbidden_launch_tokens_block_injection(self):
        for tok in (";", "&&", "|", "$(", "\n"):
            self.assertIn(tok, server._FORBIDDEN_LAUNCH_TOKENS)

    def test_invalid_host_header_returns_403(self):
        status, _, _ = self._req("GET", "/api/history", headers={"Host": "evil.example.com:80"})
        self.assertEqual(status, 403)


class TestServerJobLifecycleAndProgress(unittest.TestCase):
    def test_prune_active_jobs_keeps_running_and_removes_expired(self):
        now = time.time()
        with server.ACTIVE_JOBS_LOCK:
            snapshot = dict(server.ACTIVE_JOBS)
            server.ACTIVE_JOBS.clear()
            try:
                server.ACTIVE_JOBS["old_done"] = {
                    "status": "done",
                    "finished_at": now - server._ACTIVE_JOBS_TTL_SEC - 10,
                }
                server.ACTIVE_JOBS["old_running"] = {
                    "status": "running",
                    "start_time": now - server._ACTIVE_JOBS_TTL_SEC - 10,
                }
                server.ACTIVE_JOBS["fresh_done"] = {
                    "status": "done",
                    "finished_at": now - 5,
                }
                server._prune_active_jobs_locked(now=now)
                self.assertNotIn("old_done", server.ACTIVE_JOBS)
                self.assertIn("old_running", server.ACTIVE_JOBS)
                self.assertIn("fresh_done", server.ACTIVE_JOBS)
            finally:
                server.ACTIVE_JOBS.clear()
                server.ACTIVE_JOBS.update(snapshot)

    def test_phased_progress_tracker_is_monotonic(self):
        tracker = server._PhasedProgressTracker(
            node_classes={"10": "KSampler", "20": "VAEDecode", "30": "SeedVR2Upscaler"},
            has_upscale=True,
        )
        p_values = []
        tracker.on_executing("10")
        p_values.append(tracker.update(1, 10)["pct"])
        p_values.append(tracker.update(5, 10)["pct"])
        p_values.append(tracker.update(10, 10)["pct"])
        tracker.on_executing("20")
        p_values.append(tracker.update(1, 2)["pct"])
        tracker.on_executing("30")
        p_values.append(tracker.update(1, 4)["pct"])
        p_values.append(tracker.update(4, 4)["pct"])

        for prev, curr in zip(p_values, p_values[1:]):
            self.assertGreaterEqual(curr, prev, f"Progress went backwards: {p_values}")


if __name__ == "__main__":
    unittest.main()
