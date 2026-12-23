import json
import os
import tempfile
import unittest
from unittest.mock import patch

from modules.video_comfy import ComfyClient, EclipseWorkflowConverter


def _make_lipsync_api_prompt():
    wf_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "media", "minimaxH3Lipsync_v41.json")
    with open(wf_path, "r", encoding="utf-8") as f:
        wf_json = json.load(f)
    conv = EclipseWorkflowConverter(wf_json, object_info={})
    return conv.convert(
        modes={32: 4, 71: 2, 101: 4, 178: 4, 89: 2, 91: 2, 200: 2, 203: 2, 205: 2},
        overrides={},
        unlinks={196: ["audio_in"]},
        outputs=[208],
    )


class TestLipsyncEclipseCompat(unittest.TestCase):
    def test_patch_replaces_all_retired_loaders_and_leaves_no_dangling_links(self):
        api = _make_lipsync_api_prompt()
        retired = set(ComfyClient._RETIRED_ECLIPSE_LOADER_NODES)
        self.assertTrue(
            any(isinstance(n, dict) and n.get("class_type") in retired for n in api.values()),
            "Expected legacy template to include retired Eclipse loader nodes",
        )

        clip_ref = ComfyClient._patch_retired_eclipse_loaders(
            api_prompt=api,
            chosen_unet="minimax_h3_unet.safetensors",
            chosen_clip="qwen3vl_32b.safetensors",
            chosen_vae="minimax_h3_video_vae_fp16.safetensors",
            chosen_audio_vae="minimax_h3_audio_vae_fp16.safetensors",
            chosen_lora="minimax_h3_turbo_8step.safetensors",
            turbo=True,
        )

        self.assertEqual(clip_ref, ["h3_core_clip", 0])
        for nid, node in api.items():
            if isinstance(node, dict):
                self.assertNotIn(
                    node.get("class_type"),
                    retired,
                    f"Retired node {node.get('class_type')} ({nid}) should have been removed",
                )

        self.assertEqual(api["h3_core_unet"]["class_type"], "UNETLoader")
        self.assertEqual(api["h3_core_lora"]["class_type"], "LoraLoaderModelOnly")
        self.assertEqual(api["h3_core_clip"]["class_type"], "CLIPLoader")
        self.assertEqual(api["h3_core_vae"]["class_type"], "VAELoader")
        self.assertEqual(api["h3_core_audio_vae"]["class_type"], "VAELoader")

        # Verify no remaining links point to removed legacy loader node IDs
        valid_ids = set(api.keys())
        for nid, node in api.items():
            inps = node.get("inputs", {}) if isinstance(node, dict) else {}
            for k, v in inps.items():
                if isinstance(v, list) and len(v) == 2 and isinstance(v[0], str):
                    self.assertIn(
                        v[0],
                        valid_ids,
                        f"Node {nid}.{k} references missing node ID '{v[0]}'",
                    )

    def test_patch_without_turbo_skips_lora_node(self):
        api = _make_lipsync_api_prompt()
        ComfyClient._patch_retired_eclipse_loaders(
            api_prompt=api,
            chosen_unet="minimax_h3_unet.safetensors",
            chosen_clip="qwen3vl_32b.safetensors",
            chosen_vae="minimax_h3_video_vae_fp16.safetensors",
            chosen_audio_vae="minimax_h3_audio_vae_fp16.safetensors",
            chosen_lora="minimax_h3_turbo_8step.safetensors",
            turbo=False,
        )
        self.assertNotIn("h3_core_lora", api)
        self.assertEqual(api["h3_core_unet"]["class_type"], "UNETLoader")

    def test_build_lipsync_workflow_modern_eclipse_vs_legacy_eclipse(self):
        client = ComfyClient(base_url="http://127.0.0.1:8188")
        resolved = {
            "unet": "minimax_h3_unet.safetensors",
            "clip": "qwen3vl_32b.safetensors",
            "vae": "minimax_h3_video_vae_fp16.safetensors",
            "audio_vae": "minimax_h3_audio_vae_fp16.safetensors",
            "lora": "minimax_h3_turbo_8step.safetensors",
            "audio_encoder": "wav2vec2.safetensors",
        }
        with tempfile.TemporaryDirectory() as td:
            img = os.path.join(td, "p.png")
            aud = os.path.join(td, "a.wav")
            open(img, "wb").write(b"\x89PNG\r\n\x1a\n")
            open(aud, "wb").write(b"RIFF")

            # Scenario A: Legacy Eclipse (all nodes present) -> untouched
            with (
                patch.object(client, "upload_image", return_value="p.png"),
                patch.object(client, "upload_audio", return_value="a.wav"),
                patch.object(client, "resolve_minimax_models", return_value=resolved),
                patch.object(client, "_request", return_value={}),
                patch.object(client, "check_node_exists", return_value=True),
            ):
                wf_legacy = client.build_lipsync_workflow(img, aud, "hello", turbo=True)
                self.assertIn("1", wf_legacy)
                self.assertNotIn("h3_core_unet", wf_legacy)

            # Scenario B: Modern Eclipse v4.4.x+ (retired loaders absent) -> patched to core nodes
            retired = set(ComfyClient._RETIRED_ECLIPSE_LOADER_NODES)
            with (
                patch.object(client, "upload_image", return_value="p.png"),
                patch.object(client, "upload_audio", return_value="a.wav"),
                patch.object(client, "resolve_minimax_models", return_value=resolved),
                patch.object(client, "_request", return_value={}),
                patch.object(client, "check_node_exists", side_effect=lambda name: name not in retired),
            ):
                wf_modern = client.build_lipsync_workflow(img, aud, "hello", turbo=True)
                self.assertIn("h3_core_unet", wf_modern)
                self.assertIn("h3_core_clip", wf_modern)
                self.assertTrue(
                    any(v.get("class_type") == "MiniMax H3 Audio Timeline Planner V2 [Eclipse]" for v in wf_modern.values() if isinstance(v, dict))
                )
                for node in wf_modern.values():
                    if isinstance(node, dict):
                        self.assertNotIn(node.get("class_type"), retired)


if __name__ == "__main__":
    unittest.main()
