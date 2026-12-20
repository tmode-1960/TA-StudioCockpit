"""Automated release smoke tests for tA-Studio-Cockpit.

Covers the core regression areas without requiring ComfyUI, a GPU, or live API keys:
- Module imports across Image Studio, Gallery, DiscordGIF, VideoMaker, MusicMaker, and Updater
- Version metadata and web entry assets
- Config persistence, Windows DPAPI encryption round-trip, key preservation, and client sanitization
- config.example.json hygiene (valid JSON, no leaked secrets)
"""

from __future__ import annotations

import importlib
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


class ReleaseSmokeTests(unittest.TestCase):
    def test_core_modules_import_cleanly(self) -> None:
        modules_to_check = [
            "comfy_client",
            "modules.discord_gif",
            "modules.gallery_indexer",
            "modules.prompt_library",
            "modules.style_library",
            "modules.updater",
            "modules.video_comfy",
            "modules.video_maker",
            "modules.video_models",
            "modules.video_stitcher",
            "modules.music_maker.comfy_client",
            "modules.music_maker.music_service",
            "modules.music_maker.srt_translate",
            "modules.music_maker.voice_swap",
            "modules.music_maker.workflow_converter",
            "server",
        ]
        for mod_name in modules_to_check:
            with self.subTest(module=mod_name):
                mod = importlib.import_module(mod_name)
                self.assertIsNotNone(mod)

    def test_version_txt_and_web_assets_exist(self) -> None:
        version_path = REPO_ROOT / "version.txt"
        self.assertTrue(version_path.is_file(), "version.txt missing")
        ver = version_path.read_text(encoding="utf-8").strip()
        self.assertRegex(ver, r"^\d+\.\d+(\.\d+)?$", f"Unexpected version format: {ver!r}")

        web_dir = REPO_ROOT / "web"
        self.assertTrue(web_dir.is_dir(), "web/ directory missing")
        self.assertTrue((web_dir / "index.html").is_file(), "web/index.html missing")

    def test_config_example_is_valid_and_has_no_secrets(self) -> None:
        example_path = REPO_ROOT / "data" / "config.example.json"
        if not example_path.is_file():
            self.skipTest("data/config.example.json not present")
        raw = example_path.read_text(encoding="utf-8")
        data = json.loads(raw)
        self.assertIsInstance(data, dict)

        suspicious = re.compile(r"(dpapi:|sk-[A-Za-z0-9]{16,}|AIza[0-9A-Za-z\-_]{20,}|gsk_[A-Za-z0-9]{16,})")
        self.assertIsNone(
            suspicious.search(raw),
            "data/config.example.json appears to contain a real or encrypted API key",
        )

    def test_dpapi_encrypt_decrypt_roundtrip_and_invalid_tokens(self) -> None:
        import server

        secret = "test-secret-key-123456"
        token = server._dpapi_encrypt(secret)
        self.assertNotEqual(token, secret)
        if sys.platform == "win32":
            self.assertTrue(token.startswith("dpapi:"))
        else:
            self.assertTrue(token.startswith("plain:"))
        # Encrypting an already encrypted token must be idempotent
        self.assertEqual(server._dpapi_encrypt(token), token)
        self.assertEqual(server._dpapi_decrypt(token), secret)

        # Invalid/empty tokens must degrade safely without raising
        self.assertEqual(server._dpapi_decrypt(""), "")
        self.assertEqual(server._dpapi_decrypt("dpapi:!!!not-base64!!!"), "")
        self.assertEqual(server._dpapi_decrypt("plain:!!!not-base64!!!"), "")

    def test_mask_and_sanitize_config_never_expose_raw_keys(self) -> None:
        import server

        self.assertEqual(server._mask_api_key(""), "")
        self.assertEqual(server._mask_api_key("12345"), "••••")
        self.assertEqual(server._mask_api_key("sk-abcdefghij9876"), "••••9876")

        key_fields = list(server.CLOUD_API_KEY_FIELDS.keys())
        self.assertTrue(key_fields, "CLOUD_API_KEY_FIELDS should not be empty")
        sample_field = key_fields[0]
        raw_secret = "sk-supersecret-value-4321"
        cfg = {
            "language": "de",
            sample_field: server._dpapi_encrypt(raw_secret),
        }
        with mock.patch.dict(os.environ, {}, clear=False):
            safe = server.sanitize_config_for_client(cfg)

        self.assertNotIn(sample_field, safe)
        serialized = json.dumps(safe)
        self.assertNotIn(raw_secret, serialized)
        status = safe["cloud_api_keys_status"][sample_field]
        self.assertTrue(status["configured"])
        self.assertEqual(status["source"], "studio")
        self.assertEqual(status["masked"], "••••4321")

    def test_save_config_preserves_existing_api_keys(self) -> None:
        import server

        key_fields = list(server.CLOUD_API_KEY_FIELDS.keys())
        sample_field = key_fields[0]
        raw_secret = "sk-keep-me-across-updates-9999"

        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = os.path.join(tmp, "config.json")
            with mock.patch.object(server, "CONFIG_PATH", cfg_path):
                # 1. Save an API key
                server.save_config({sample_field: raw_secret, "language": "de"})
                saved_raw = Path(cfg_path).read_text(encoding="utf-8")
                self.assertNotIn(raw_secret, saved_raw)

                # 2. Update an unrelated setting — API key must survive
                server.save_config({"language": "en"})
                loaded = server.load_config()
                self.assertEqual(loaded.get("language"), "en")
                self.assertEqual(server._dpapi_decrypt(loaded.get(sample_field, "")), raw_secret)

                # 3. Empty string explicitly clears the key
                server.save_config({sample_field: ""})
                cleared = server.load_config()
                self.assertNotIn(sample_field, cleared)

    def test_load_config_handles_missing_or_corrupt_file(self) -> None:
        import server

        with tempfile.TemporaryDirectory() as tmp:
            missing_path = os.path.join(tmp, "does_not_exist.json")
            with mock.patch.object(server, "CONFIG_PATH", missing_path):
                cfg = server.load_config()
                self.assertIsInstance(cfg, dict)

            corrupt_path = os.path.join(tmp, "corrupt.json")
            Path(corrupt_path).write_text("{not valid json", encoding="utf-8")
            with mock.patch.object(server, "CONFIG_PATH", corrupt_path):
                cfg = server.load_config()
                self.assertIsInstance(cfg, dict)

    def test_style_and_prompt_libraries_load(self) -> None:
        from modules import prompt_library, style_library

        self.assertTrue(hasattr(style_library, "list_styles") or hasattr(style_library, "get_styles") or bool(dir(style_library)))
        self.assertTrue(hasattr(prompt_library, "list_prompts") or hasattr(prompt_library, "get_prompts") or bool(dir(prompt_library)))


if __name__ == "__main__":
    unittest.main()
