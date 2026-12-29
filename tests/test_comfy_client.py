"""Unit tests for Image Studio workflow building in comfy_client.py."""

import os
import unittest

import comfy_client


REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WF_PATH = os.path.join(REPO_ROOT, "workflows", "TA-FLEXMOD-LLM_v2.97.json")


class TestComfyClientFlexmod(unittest.TestCase):
    def _assert_no_dangling_links(self, api_prompt: dict):
        valid_ids = set(api_prompt.keys())
        for nid, node in api_prompt.items():
            inputs = node.get("inputs", {})
            if not isinstance(inputs, dict):
                continue
            for key, val in inputs.items():
                if isinstance(val, list) and len(val) == 2 and isinstance(val[0], str):
                    self.assertIn(
                        val[0],
                        valid_ids,
                        f"Node {nid}.{key} references missing node '{val[0]}'",
                    )

    def test_build_flexmod_api_prompt_default_has_valid_graph(self):
        if not os.path.exists(WF_PATH):
            self.skipTest(f"Workflow missing: {WF_PATH}")
        prompt = comfy_client.build_flexmod_api_prompt(
            wf_path=WF_PATH,
            model_preset="default",
            sampler_preset="default",
            prompt="A serene alpine lake at sunrise",
            neg_prompt="blurry, low quality",
            width=1024,
            height=576,
            seed=42,
        )
        self.assertIsInstance(prompt, dict)
        self.assertGreater(len(prompt), 0)
        self._assert_no_dangling_links(prompt)

    def test_build_flexmod_api_prompt_with_i2i_and_loras(self):
        if not os.path.exists(WF_PATH):
            self.skipTest(f"Workflow missing: {WF_PATH}")
        prompt = comfy_client.build_flexmod_api_prompt(
            wf_path=WF_PATH,
            model_preset="default",
            sampler_preset="default",
            prompt="Cyberpunk street in rain",
            i2i_image="input_ref.png",
            loras=[{"name": "detail.safetensors", "strength": 0.7, "enabled": True}],
            width=768,
            height=768,
            seed=123,
        )
        self.assertIsInstance(prompt, dict)
        self.assertGreater(len(prompt), 0)
        self._assert_no_dangling_links(prompt)


if __name__ == "__main__":
    unittest.main()
