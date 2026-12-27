"""Unit tests for BExplains RefPack multi-image encoding and default resolution."""

import os
import tempfile
import unittest

from modules.video_comfy import ComfyClient


class _FakeEncodeComfy(ComfyClient):
    """Offline ComfyClient stub capturing queued RefPack encoding workflows."""

    def __init__(self, optional_inputs=None, has_image_batch=True):
        super().__init__(base_url="http://127.0.0.1:8188")
        self._optional_inputs = optional_inputs if optional_inputs is not None else {}
        self._has_image_batch = has_image_batch
        self.queued_workflows = []

    def is_alive(self, timeout=2.0, retries=1, retry_delay=0.0):
        return True

    def check_node_exists(self, node_name: str) -> bool:
        if node_name in ("BExplainsH3EncodeImages", "BExplainsSaveRefPack"):
            return True
        if node_name == "ImageBatch":
            return self._has_image_batch
        return False

    def resolve_minimax_models(self, plato_key: str = "") -> dict:
        return {"vae": "minimax_video_vae.safetensors"}

    def upload_image(self, image_path: str) -> str:
        return os.path.basename(image_path)

    def _request(self, path: str, method: str = "GET", data=None, timeout: int = 30):
        if path == "/api/object_info/BExplainsH3EncodeImages":
            return {
                "BExplainsH3EncodeImages": {
                    "input": {"optional": self._optional_inputs}
                }
            }
        return {}

    def queue_prompt(self, workflow: dict) -> str:
        self.queued_workflows.append(workflow)
        return "pid_test"

    def wait_for_completion(self, prompt_id: str, timeout: int = 300):
        return {}

    def get_refpacks_dir(self, configured_comfy_dir: str = ""):
        return None


class TestRefPackEncoding(unittest.TestCase):
    def test_single_image_defaults_to_1mp(self):
        client = _FakeEncodeComfy(optional_inputs={"images": ["IMAGE"]})
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
            p1 = tf.name
        try:
            ok, saved = client.encode_image_refpack([p1], "test_pack")
            self.assertTrue(ok)
            self.assertEqual(saved, "test_pack.safetensors")
            wf = client.queued_workflows[-1]
            enc = wf["2"]["inputs"]
            self.assertEqual(enc["reference_megapixels"], 1.0)
            self.assertEqual(enc["images"], ["10", 0])
            self.assertNotIn("image_2", enc)
        finally:
            os.remove(p1)

    def test_multi_image_uses_separate_sockets_when_supported(self):
        client = _FakeEncodeComfy(
            optional_inputs={"images": ["IMAGE"], "image_2": ["IMAGE"], "image_3": ["IMAGE"]}
        )
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f1, \
                tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f2:
            p1, p2 = f1.name, f2.name
        try:
            ok, _ = client.encode_image_refpack([p1, p2], "hero_pack", reference_megapixels=1.2)
            self.assertTrue(ok)
            wf = client.queued_workflows[-1]
            enc = wf["2"]["inputs"]
            self.assertEqual(enc["reference_megapixels"], 1.2)
            self.assertEqual(enc["images"], ["10", 0])
            self.assertEqual(enc["image_2"], ["11", 0])
            self.assertNotIn("batch_0", wf)
        finally:
            os.remove(p1)
            os.remove(p2)

    def test_multi_image_falls_back_to_image_batch_for_older_nodes(self):
        client = _FakeEncodeComfy(optional_inputs={"images": ["IMAGE"]}, has_image_batch=True)
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f1, \
                tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f2:
            p1, p2 = f1.name, f2.name
        try:
            ok, _ = client.encode_image_refpack([p1, p2], "legacy_pack", reference_megapixels=1.0)
            self.assertTrue(ok)
            wf = client.queued_workflows[-1]
            self.assertIn("batch_0", wf)
            self.assertEqual(wf["batch_0"]["class_type"], "ImageBatch")
            self.assertEqual(wf["2"]["inputs"]["images"], ["batch_0", 0])
            self.assertNotIn("image_2", wf["2"]["inputs"])
        finally:
            os.remove(p1)
            os.remove(p2)


if __name__ == "__main__":
    unittest.main()
