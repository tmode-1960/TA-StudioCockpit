"""Unit tests for the Clean-Room MiniMax H3 Two-Pass workflow & latent storage."""

import os
import tempfile
import time
import unittest

from modules import video_maker
from modules.video_comfy import ComfyClient


class _FakeTwoPassComfy(ComfyClient):
    """ComfyClient stub with configurable node availability for offline graph tests."""

    def __init__(self, available_nodes):
        super().__init__(base_url="http://127.0.0.1:8188")
        self._available_nodes = set(available_nodes)

    def check_node_exists(self, node_name: str) -> bool:
        return node_name in self._available_nodes

    def resolve_minimax_models(self, plato_key: str = "") -> dict:
        return {
            "unet": "minimax_h3.safetensors",
            "clip": "minimax_clip.safetensors",
            "vae": "minimax_video_vae.safetensors",
            "audio_vae": "minimax_audio_vae.safetensors",
            "turbo_lora": "minimax_turbo.safetensors",
        }

    def _resolve_turbo_config(self, resolved: dict, turbo: bool = True, turbo_mode: str = ""):
        return (False, None, 8 if turbo else 20)

    def _inject_h3_plato_key_patch(self, wf: dict, clip_ref: list, plato_key: str = "") -> list:
        return clip_ref

    def _inject_h3_memory_patches(self, wf: dict, model_ref: list, chunk_ffn: bool = False, fused_mod: bool = False) -> list:
        return model_ref


class TestH3TwoPassWorkflows(unittest.TestCase):
    BASE_NODES = {
        "SaveLatent",
        "LoadLatent",
        "VAEDecode",
        "VAEDecodeAudio",
        "VHS_VideoCombine",
        "MiniMaxH3SigmaShift",
        "MiniMaxH3ImageToVideo",
    }

    def test_draft_workflow_saves_latent_and_preview(self):
        client = _FakeTwoPassComfy(self.BASE_NODES)
        wf = client.build_h3_twopass_draft_workflow(
            prompt="cinematic portrait in golden hour",
            duration=4.0,
            fps=24,
            width=832,
            height=480,
            seed=12345,
            draft_id="draft_01",
            preview_crf=27,
        )
        self.assertIn("tp_save_latent", wf)
        self.assertEqual(wf["tp_save_latent"]["class_type"], "SaveLatent")
        self.assertEqual(wf["tp_save_latent"]["inputs"]["samples"], ["9", 0])
        self.assertEqual(wf["9"]["class_type"], "KSampler")
        self.assertEqual(wf["9"]["inputs"]["denoise"], 1.0)
        self.assertEqual(wf["tp_preview_vhs"]["class_type"], "VHS_VideoCombine")
        self.assertEqual(wf["tp_preview_vhs"]["inputs"]["crf"], 27)
        self.assertIn("audio", wf["tp_preview_vhs"]["inputs"])

    def test_finalize_workflow_uses_3d_upscaler_when_available(self):
        client = _FakeTwoPassComfy(self.BASE_NODES | {"MinimaxH3LatentUpscaler3D"})
        wf = client.build_h3_twopass_finalize_workflow(
            latent_filename="tA_h3tp_draft_01.latent",
            prompt="cinematic portrait refined",
            duration=4.0,
            fps=24,
            width=832,
            height=480,
            seed=12345,
            denoise=0.4,
            upscale_scale=1.5,
            draft_id="draft_01",
            crf=18,
        )
        self.assertEqual(wf["tp_load_latent"]["class_type"], "LoadLatent")
        self.assertEqual(wf["tp_load_latent"]["inputs"]["latent"], "tA_h3tp_draft_01.latent")
        self.assertEqual(wf["tp_latent_up"]["class_type"], "MinimaxH3LatentUpscaler3D")
        self.assertEqual(wf["tp_latent_up"]["inputs"]["latent"], ["tp_load_latent", 0])
        self.assertEqual(wf["tp_latent_up"]["inputs"]["mode"], "scale by multiplier")
        self.assertEqual(wf["tp_latent_up"]["inputs"]["mode.scale"], 1.5)
        self.assertEqual(wf["tp_latent_up"]["inputs"]["align"], 32)
        self.assertEqual(wf["tp_latent_up"]["inputs"]["precision"], "fp16")
        self.assertEqual(wf["tp_latent_up"]["inputs"]["device"], "cuda")
        self.assertTrue(wf["tp_latent_up"]["inputs"]["enable_temporal_chunking"])
        self.assertTrue(wf["tp_latent_up"]["inputs"]["force_unload"])
        self.assertIn("model_name", wf["tp_latent_up"]["inputs"])
        self.assertEqual(wf["9"]["inputs"]["latent_image"], ["tp_latent_up", 0])
        self.assertAlmostEqual(wf["9"]["inputs"]["denoise"], 0.4)
        self.assertEqual(wf["tp_final_vhs"]["inputs"]["crf"], 18)

    def test_finalize_workflow_falls_back_to_latent_upscale_by(self):
        client = _FakeTwoPassComfy(self.BASE_NODES | {"LatentUpscaleBy"})
        wf = client.build_h3_twopass_finalize_workflow(
            latent_filename="tA_h3tp_draft_02.latent",
            prompt="test",
            upscale_scale=1.25,
            denoise=0.35,
            draft_id="draft_02",
        )
        self.assertEqual(wf["tp_latent_up"]["class_type"], "LatentUpscaleBy")
        self.assertEqual(wf["tp_latent_up"]["inputs"]["scale_by"], 1.25)

    def test_redecode_workflow_has_no_sampling_nodes(self):
        client = _FakeTwoPassComfy(self.BASE_NODES)
        wf = client.build_h3_twopass_redecode_workflow(
            latent_filename="tA_h3tp_draft_01.latent",
            fps=24.0,
            crf=14,
            draft_id="draft_01",
            decode_audio=True,
        )
        class_types = {node["class_type"] for node in wf.values()}
        self.assertIn("LoadLatent", class_types)
        self.assertIn("VAEDecode", class_types)
        self.assertIn("VAEDecodeAudio", class_types)
        self.assertIn("VHS_VideoCombine", class_types)
        self.assertNotIn("KSampler", class_types)
        self.assertNotIn("UNETLoader", class_types)
        self.assertNotIn("CLIPLoader", class_types)
        self.assertEqual(wf["tp_redecode_vhs"]["inputs"]["crf"], 14)

    def test_draft_workflow_separates_av_latent_before_save(self):
        client = _FakeTwoPassComfy(
            self.BASE_NODES | {"LTXVSeparateAVLatent", "LTXVConcatAVLatent"}
        )
        wf = client.build_h3_twopass_draft_workflow(
            prompt="nested tensor test",
            duration=4.0,
            fps=24,
            width=832,
            height=480,
            seed=7,
            draft_id="draft_av",
        )
        self.assertEqual(wf["tp_sep_av"]["class_type"], "LTXVSeparateAVLatent")
        self.assertEqual(wf["tp_sep_av"]["inputs"]["av_latent"], ["9", 0])
        self.assertEqual(wf["tp_save_latent"]["inputs"]["samples"], ["tp_sep_av", 0])
        self.assertEqual(wf["tp_save_audio_latent"]["class_type"], "SaveLatent")
        self.assertEqual(wf["tp_save_audio_latent"]["inputs"]["samples"], ["tp_sep_av", 1])

    def test_finalize_workflow_concats_av_latent_for_h3_sampler(self):
        client = _FakeTwoPassComfy(
            self.BASE_NODES | {"LTXVSeparateAVLatent", "LTXVConcatAVLatent"}
        )
        wf = client.build_h3_twopass_finalize_workflow(
            latent_filename="tA_h3tp_draft_av.latent",
            audio_latent_filename="tA_h3tp_draft_av_audio.latent",
            prompt="nested tensor finalize",
            duration=4.0,
            fps=24,
            width=832,
            height=480,
            seed=7,
            denoise=0.45,
            draft_id="draft_av",
        )
        self.assertEqual(wf["tp_load_audio_latent"]["class_type"], "LoadLatent")
        self.assertEqual(wf["tp_load_audio_latent"]["inputs"]["latent"], "tA_h3tp_draft_av_audio.latent")
        self.assertEqual(wf["tp_concat_av"]["class_type"], "LTXVConcatAVLatent")
        self.assertEqual(wf["tp_concat_av"]["inputs"]["video_latent"], ["tp_load_latent", 0])
        self.assertEqual(wf["tp_concat_av"]["inputs"]["audio_latent"], ["tp_load_audio_latent", 0])
        self.assertEqual(wf["9"]["inputs"]["latent_image"], ["tp_concat_av", 0])

    def test_redecode_workflow_uses_separate_audio_latent(self):
        client = _FakeTwoPassComfy(
            self.BASE_NODES | {"LTXVSeparateAVLatent", "LTXVConcatAVLatent"}
        )
        wf = client.build_h3_twopass_redecode_workflow(
            latent_filename="tA_h3tp_draft_av.latent",
            audio_latent_filename="tA_h3tp_draft_av_audio.latent",
            fps=24.0,
            crf=16,
            draft_id="draft_av",
            decode_audio=True,
        )
        self.assertEqual(wf["10"]["inputs"]["samples"], ["tp_load_latent", 0])
        self.assertEqual(wf["tp_load_audio_latent"]["inputs"]["latent"], "tA_h3tp_draft_av_audio.latent")
        self.assertEqual(wf["11"]["inputs"]["samples"], ["tp_load_audio_latent", 0])


class TestH3TwoPassStorage(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._orig_data_dir = video_maker.DATA_DIR
        video_maker.DATA_DIR = self._tmp.name

    def tearDown(self):
        video_maker.DATA_DIR = self._orig_data_dir
        self._tmp.cleanup()

    def _create_draft(self, draft_id: str, age_days: float = 0.0, size_bytes: int = 1024):
        d_dir = video_maker._h3tp_draft_dir(draft_id)
        os.makedirs(d_dir, exist_ok=True)
        with open(os.path.join(d_dir, "pass1.latent"), "wb") as f:
            f.write(b"\x01" * size_bytes)
        ts = time.time() - age_days * 86400.0
        video_maker._save_h3tp_meta(
            draft_id,
            {
                "id": draft_id,
                "title": draft_id,
                "created_at": ts,
                "updated_at": ts,
                "stages": ["draft"],
            },
        )

    def test_sanitize_blocks_path_traversal(self):
        safe = video_maker._sanitize_h3tp_id("../evil/name")
        self.assertNotIn("..", safe)
        self.assertNotIn("/", safe)
        self.assertNotIn("\\", safe)

    def test_list_stats_delete_and_cleanup(self):
        self._create_draft("d_new", age_days=0.1, size_bytes=2048)
        self._create_draft("d_mid", age_days=2.0, size_bytes=2048)
        self._create_draft("d_old", age_days=10.0, size_bytes=2048)

        drafts = video_maker._list_h3tp_drafts()
        self.assertEqual([d["id"] for d in drafts], ["d_new", "d_mid", "d_old"])

        stats = video_maker._get_h3tp_storage_stats(drafts)
        self.assertEqual(stats["draft_count"], 3)
        self.assertEqual(stats["latent_bytes"], 6144)

        res_age = video_maker._cleanup_h3tp_drafts(max_age_days=5.0)
        self.assertEqual(res_age["deleted_count"], 1)
        self.assertEqual(res_age["deleted_ids"], ["d_old"])

        res_keep = video_maker._cleanup_h3tp_drafts(keep_latest=1)
        self.assertEqual(res_keep["deleted_count"], 1)
        self.assertEqual(res_keep["deleted_ids"], ["d_mid"])

        ok_del, freed = video_maker._delete_h3tp_draft("d_new")
        self.assertTrue(ok_del)
        self.assertGreater(freed, 0)
        self.assertEqual(video_maker._list_h3tp_drafts(), [])


if __name__ == "__main__":
    unittest.main()
