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

    def test_finalize_pdd_acc_falls_back_to_turbo_lora_and_snaps_17k5(self):
        class _TurboStub(_FakeTwoPassComfy):
            def resolve_obvpm_pdd_acc(self, unet_name: str):
                return {"param_name": "pdd_file", "file": "MiniMax-H3-FL2VA-Acc-8Step.safetensors", "model_idx": 0, "sigmas_idx": 1, "all_inputs": {}}

            def _resolve_turbo_config(self, resolved: dict, turbo: bool = True, turbo_mode: str = ""):
                if turbo_mode == "turbo" and turbo:
                    return (True, "minimax_turbo_8step.safetensors", 8)
                return (False, None, 20)

        client = _TurboStub(
            self.BASE_NODES
            | {"LatentUpscaleModelLoader", "MiniMaxH3LatentUpscaleWithModel"}
        )
        for dur, expected_len in ((5.0, 124), (6.0, 158), (7.0, 175), (9.0, 226)):
            wf = client.build_h3_twopass_finalize_workflow(
                latent_filename="scene_001.t01.pass1.latent",
                prompt="misty fjord",
                duration=dur,
                fps=24,
                width=960,
                height=544,
                upscale_scale=1.5,
                denoise=0.30,
                turbo=True,
                turbo_mode="pdd_acc",
                draft_id="sc_01",
            )
            self.assertEqual(wf["7"]["inputs"]["length"], expected_len)
            self.assertIn("1_lora", wf)
            self.assertEqual(wf["1_lora"]["inputs"]["lora_name"], "minimax_turbo_8step.safetensors")
            self.assertEqual(wf["tp_latent_up"]["class_type"], "MiniMaxH3LatentUpscaleWithModel")
            self.assertNotIn("scale_by", wf["tp_latent_up"]["inputs"])
            self.assertEqual(wf["tp_latent_up"]["inputs"]["width"], 1440)
            self.assertEqual(wf["tp_latent_up"]["inputs"]["height"], 800)

    def test_finalize_latent_upscaler_engine_selector(self):
        client = _FakeTwoPassComfy(
            self.BASE_NODES
            | {
                "LatentUpscaleModelLoader",
                "MiniMaxH3LatentUpscaleWithModel",
                "H3CausalUpsampler",
                "MinimaxH3LatentUpscaler3D",
            }
        )
        wf_auto = client.build_h3_twopass_finalize_workflow(
            latent_filename="s1.latent",
            prompt="test",
            duration=4.0,
            upscale_scale=1.5,
            latent_upscaler_engine="auto",
        )
        self.assertEqual(wf_auto["tp_latent_up"]["class_type"], "MiniMaxH3LatentUpscaleWithModel")

        wf_causal = client.build_h3_twopass_finalize_workflow(
            latent_filename="s1.latent",
            prompt="test",
            duration=4.0,
            width=1280,
            height=704,
            upscale_scale=1.5,
            latent_upscaler_engine="causal",
        )
        self.assertEqual(wf_causal["tp_latent_up"]["class_type"], "H3CausalUpsampler")
        self.assertEqual(wf_causal["tp_latent_up"]["inputs"]["chunk_size"], "5")
        self.assertEqual(wf_causal["tp_latent_up"]["inputs"]["samples"], ["tp_load_latent", 0])
        self.assertEqual(wf_causal["7"]["inputs"]["width"], 2560)
        self.assertEqual(wf_causal["7"]["inputs"]["height"], 1408)

        wf_3d = client.build_h3_twopass_finalize_workflow(
            latent_filename="s1.latent",
            prompt="test",
            duration=4.0,
            upscale_scale=1.5,
            latent_upscaler_engine="3d",
        )
        self.assertEqual(wf_3d["tp_latent_up"]["class_type"], "MinimaxH3LatentUpscaler3D")

        wf_fallback = _FakeTwoPassComfy(
            self.BASE_NODES | {"LatentUpscaleModelLoader", "MiniMaxH3LatentUpscaleWithModel"}
        ).build_h3_twopass_finalize_workflow(
            latent_filename="s1.latent",
            prompt="test",
            duration=4.0,
            upscale_scale=1.5,
            latent_upscaler_engine="causal",
        )
        self.assertEqual(wf_fallback["tp_latent_up"]["class_type"], "MiniMaxH3LatentUpscaleWithModel")

    def test_build_h3_latent_seedvr2_workflow_skips_sampling(self):
        from unittest.mock import patch

        client = _FakeTwoPassComfy(self.BASE_NODES | {"VAEDecodeAudio"})
        with patch.object(
            client,
            "resolve_seedvr2_models",
            return_value={
                "dit": "seedvr2_ema_7b_fp16.safetensors",
                "vae": "ema_vae_fp16.safetensors",
                "attention_mode": "sdpa",
            },
        ):
            wf = client.build_h3_latent_seedvr2_workflow(
                latent_filename="s1.pass1.latent",
                audio_latent_filename="s1.pass1.audio.latent",
                target_res="1080p",
                fps=24.0,
                blocks_to_swap=0,
                batch_size=17,
                crf=14,
                draft_id="proj_s001",
            )
        classes = {n["class_type"] for n in wf.values()}
        self.assertNotIn("KSampler", classes)
        self.assertEqual(wf["h3_vae_decode"]["inputs"]["samples"], ["tp_load_latent", 0])
        self.assertEqual(wf["svr_up"]["inputs"]["image"], ["h3_vae_decode", 0])
        self.assertEqual(wf["svr_up"]["inputs"]["batch_size"], 17)
        self.assertTrue(wf["svr_vae"]["inputs"]["decode_tiled"])
        self.assertEqual(wf["svr_save"]["inputs"]["images"], ["svr_up", 0])
        self.assertEqual(wf["svr_save"]["inputs"]["crf"], 14)
        self.assertEqual(wf["svr_save"]["inputs"]["audio"], ["h3_audio_decode", 0])

    def test_render_finalize_resolves_sibling_pass1_audio_latent(self):
        from unittest.mock import patch

        client = _FakeTwoPassComfy(self.BASE_NODES | {"LTXVSeparateAVLatent", "LTXVConcatAVLatent"})
        with tempfile.TemporaryDirectory() as td:
            vid_lat = os.path.join(td, "scene_001.t01.pass1.latent")
            aud_lat = os.path.join(td, "scene_001.t01.pass1.audio.latent")
            out_mp4 = os.path.join(td, "out.mp4")
            with open(vid_lat, "wb") as f:
                f.write(b"v")
            with open(aud_lat, "wb") as f:
                f.write(b"a")

            staged = []

            def _fake_stage(local_path, dest_name, configured_comfy_dir=""):
                staged.append((os.path.basename(local_path), dest_name))
                return True, dest_name

            captured = {}

            def _fake_build(**kwargs):
                captured.update(kwargs)
                return {"1": {"class_type": "Dummy"}}

            def _fake_dl(item, dest):
                with open(dest, "wb") as f:
                    f.write(b"mp4")
                return True

            with (
                patch.object(client, "is_alive", return_value=True),
                patch.object(client, "stage_latent_to_comfy", side_effect=_fake_stage),
                patch.object(client, "build_h3_twopass_finalize_workflow", side_effect=_fake_build),
                patch.object(client, "queue_prompt", return_value="pid_1"),
                patch.object(client, "wait_for_completion", return_value=[{"filename": "f.mp4", "subfolder": "", "type": "output"}]),
                patch.object(client, "_download_comfy_artifact", side_effect=_fake_dl),
            ):
                ok, _res = client.render_h3_twopass_finalize(
                    draft_id="proj_s001",
                    latent_path=vid_lat,
                    prompt="test",
                    duration=5.0,
                    fps=24,
                    width=960,
                    height=544,
                    seed=1,
                    dest_path=out_mp4,
                    denoise=0.30,
                    upscale_scale=1.5,
                    overlap_frames=22,
                )
            self.assertTrue(ok)
            self.assertIn(("scene_001.t01.pass1.audio.latent", "tA_h3tp_proj_s001_audio.latent"), staged)
            self.assertEqual(captured["audio_latent_filename"], "tA_h3tp_proj_s001_audio.latent")
            self.assertEqual(captured["overlap_frames"], 22)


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


class TestH3SceneChainFinalizeRebuild(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._orig_data_dir = video_maker.DATA_DIR
        video_maker.DATA_DIR = self._tmp.name

    def tearDown(self):
        video_maker.DATA_DIR = self._orig_data_dir
        self._tmp.cleanup()

    def _setup_project(self, project_id: str, scene_count: int):
        proj_dir = os.path.join(self._tmp.name, "proj")
        paths = video_maker._h3sc_paths(project_id, project_dir=proj_dir, create=True)
        for idx in range(1, scene_count + 1):
            lat = os.path.join(paths["latents"], f"scene_{idx:03d}.t01.pass1.latent")
            trimmed = os.path.join(paths["latents"], f"scene_{idx:03d}.final_trimmed.mp4")
            fin_name = video_maker.sanitize_video_title(f"{project_id}_s{idx:03d}_final", default_prefix=f"h3sc_s{idx:03d}_final")
            fin_path = os.path.join(paths["finals"], fin_name)
            for fp, payload in ((lat, b"lat"), (trimmed, f"old_trim_{idx}".encode()), (fin_path, f"old_fin_{idx}".encode())):
                with open(fp, "wb") as f:
                    f.write(payload)
            video_maker._save_h3sc_scene_meta(project_id, idx, {
                "scene_index": idx,
                "pass1_latent": lat,
                "final_file": fin_name,
                "duration": 4.0,
                "fps": 24,
                "width": 960,
                "height": 544,
                "seed": 100 + idx,
                "status": "finalized",
            })
        return proj_dir, paths

    def test_refinalizing_single_scene_rebuilds_full_final_chain(self):
        from unittest.mock import patch

        project_id = "frozen_v5"
        proj_dir, paths = self._setup_project(project_id, scene_count=7)
        target_meta = video_maker._load_h3sc_scene_meta(project_id, 3)

        class _FakeComfy:
            def render_h3_twopass_finalize(self, **kwargs):
                with open(kwargs["dest_path"], "wb") as f:
                    f.write(b"new_s003_final")
                return True, kwargs["dest_path"]

        concat_calls = []

        def _fake_trim(src, dst, start_sec, dur_sec):
            with open(src, "rb") as sf, open(dst, "wb") as df:
                df.write(sf.read() + b"_trimmed")
            return True

        def _fake_concat(inputs, out_path, **kwargs):
            concat_calls.append((list(inputs), out_path))
            with open(out_path, "wb") as f:
                f.write(b"rebuilt_chain")
            return True, "ok"

        with (
            patch.object(video_maker, "_get_comfy", return_value=_FakeComfy()),
            patch.object(video_maker, "_h3sc_trim_clip_exact", side_effect=_fake_trim),
            patch.object(video_maker, "concat_segments", side_effect=_fake_concat),
        ):
            video_maker._h3sc_finalize_worker(
                project_id=project_id,
                targets=[target_meta],
                upscale_scale=1.5,
                denoise=0.4,
                crf=14,
                steps_override=None,
                use_latent_upscaler=True,
                keep_draft_audio=False,
                plato_key="",
                master_audio="",
                master_audio_start=0.0,
                project_dir=proj_dir,
            )

        self.assertEqual(len(concat_calls), 1)
        inputs, out_path = concat_calls[0]
        self.assertEqual(
            [os.path.basename(p) for p in inputs],
            [f"scene_{i:03d}.final_trimmed.mp4" for i in range(1, 8)],
        )
        self.assertTrue(out_path.endswith("frozen_v5_final_chain.mp4"))
        with open(os.path.join(paths["latents"], "scene_003.final_trimmed.mp4"), "rb") as f:
            self.assertEqual(f.read(), b"new_s003_final_trimmed")
        self.assertIn("frozen_v5_final_chain.mp4", video_maker.active_job["output_file"])
        self.assertIn("&v=", video_maker.active_job["output_file"])

    def test_refinalizing_subset_preserves_all_scenes_and_uses_fallback_on_trim_failure(self):
        from unittest.mock import patch

        project_id = "subset_v5"
        proj_dir, paths = self._setup_project(project_id, scene_count=4)
        # Remove scene 4's trimmed clip to verify fallback to scene 4's final_file
        os.remove(os.path.join(paths["latents"], "scene_004.final_trimmed.mp4"))
        targets = [
            video_maker._load_h3sc_scene_meta(project_id, 2),
            video_maker._load_h3sc_scene_meta(project_id, 3),
        ]

        class _FakeComfy:
            def render_h3_twopass_finalize(self, **kwargs):
                with open(kwargs["dest_path"], "wb") as f:
                    f.write(b"new_clip")
                return True, kwargs["dest_path"]

        concat_calls = []

        def _fake_concat(inputs, out_path, **kwargs):
            concat_calls.append(list(inputs))
            with open(out_path, "wb") as f:
                f.write(b"rebuilt_chain")
            return True, "ok"

        with (
            patch.object(video_maker, "_get_comfy", return_value=_FakeComfy()),
            patch.object(video_maker, "_h3sc_trim_clip_exact", return_value=False),
            patch.object(video_maker, "concat_segments", side_effect=_fake_concat),
        ):
            video_maker._h3sc_finalize_worker(
                project_id=project_id,
                targets=targets,
                upscale_scale=1.5,
                denoise=0.4,
                crf=14,
                steps_override=None,
                use_latent_upscaler=True,
                keep_draft_audio=False,
                plato_key="",
                master_audio="",
                master_audio_start=0.0,
                project_dir=proj_dir,
            )

        self.assertEqual(len(concat_calls), 1)
        basenames = [os.path.basename(p) for p in concat_calls[0]]
        self.assertEqual(
            basenames,
            [
                "scene_001.final_trimmed.mp4",
                "subset_v5_s002_final.mp4",
                "subset_v5_s003_final.mp4",
                "subset_v5_s004_final.mp4",
            ],
        )

    def test_single_scene_project_does_not_create_final_chain(self):
        from unittest.mock import patch

        project_id = "solo_v5"
        proj_dir, _paths = self._setup_project(project_id, scene_count=1)
        target_meta = video_maker._load_h3sc_scene_meta(project_id, 1)

        class _FakeComfy:
            def render_h3_twopass_finalize(self, **kwargs):
                with open(kwargs["dest_path"], "wb") as f:
                    f.write(b"solo_final")
                return True, kwargs["dest_path"]

        with (
            patch.object(video_maker, "_get_comfy", return_value=_FakeComfy()),
            patch.object(video_maker, "_h3sc_trim_clip_exact", return_value=False),
            patch.object(video_maker, "concat_segments") as mock_concat,
        ):
            video_maker._h3sc_finalize_worker(
                project_id=project_id,
                targets=[target_meta],
                upscale_scale=1.5,
                denoise=0.4,
                crf=14,
                steps_override=None,
                use_latent_upscaler=True,
                keep_draft_audio=False,
                plato_key="",
                master_audio="",
                master_audio_start=0.0,
                project_dir=proj_dir,
            )

        mock_concat.assert_not_called()
        self.assertIn("solo_v5_s001_final.mp4", video_maker.active_job["output_file"])

    def test_seedvr2_from_latent_ignores_scene_profile_scale_override(self):
        from unittest.mock import patch

        project_id = "svr_override_v5"
        proj_dir, _paths = self._setup_project(project_id, scene_count=1)
        video_maker._save_h3sc_scene_meta(project_id, 1, {"d_premium_profile": "d_premium_plus"})
        target_meta = video_maker._load_h3sc_scene_meta(project_id, 1)
        captured = {}

        class _FakeComfy:
            def get_h3_d_premium_profile(self, name):
                return {"upscale_scale": 2.0, "pass2_denoise": 0.25, "pass2_steps": 4, "crf": 15} if name else None

            def render_h3_latent_seedvr2_upscale(self, **kwargs):
                captured.update(kwargs)
                with open(kwargs["dest_path"], "wb") as f:
                    f.write(b"svr_1080p")
                return True, kwargs["dest_path"]

        with (
            patch.object(video_maker, "_get_comfy", return_value=_FakeComfy()),
            patch.object(video_maker, "_auto_seedvr2_params_for_vram", return_value=(8, 9, 24.0)),
            patch.object(video_maker, "_h3sc_trim_clip_exact", return_value=False),
            patch.object(video_maker, "concat_segments"),
        ):
            video_maker._h3sc_finalize_worker(
                project_id=project_id,
                targets=[target_meta],
                upscale_scale=1.5,
                denoise=0.30,
                crf=14,
                steps_override=None,
                use_latent_upscaler=True,
                latent_upscaler_engine="seedvr2",
                keep_draft_audio=False,
                plato_key="",
                master_audio="",
                master_audio_start=0.0,
                project_dir=proj_dir,
            )

        self.assertEqual(captured["target_res"], "1080p")
        self.assertEqual(captured["blocks_to_swap"], 8)
        self.assertEqual(captured["batch_size"], 9)

    def test_build_recavsr_workflow_wiring(self):
        client = _FakeTwoPassComfy({"VHS_LoadVideo", "SaveVideo", "ReCaVSRLoader", "ReCaVSRUpscale"})
        wf = client.build_recavsr_workflow(
            uploaded_video="clip.mp4",
            model_name="transformer_int8_convrot.safetensors",
            scale=2.0,
            fps=24.0,
            crf=16,
        )
        self.assertEqual(wf["2"]["class_type"], "ReCaVSRLoader")
        self.assertEqual(wf["2"]["inputs"]["transformer"], "transformer_int8_convrot.safetensors")
        self.assertEqual(wf["3"]["class_type"], "ReCaVSRUpscale")
        self.assertEqual(wf["3"]["inputs"]["scale"], 2.0)
        self.assertEqual(wf["3"]["inputs"]["decoder"], "flashdecoder")
        self.assertEqual(wf["3"]["inputs"]["kernels"], "fast")
        self.assertEqual(wf["3"]["inputs"]["images"], ["1", 0])
        self.assertEqual(wf["3"]["inputs"]["model"], ["2", 0])
        self.assertEqual(wf["4"]["class_type"], "SaveVideo")
        self.assertEqual(wf["4"]["inputs"]["video"], ["3", 0])

    def test_finalize_honors_explicit_crf_over_scene_profile(self):
        from unittest.mock import patch

        project_id = "crf_honor_v5"
        proj_dir, _paths = self._setup_project(project_id, scene_count=1)
        video_maker._save_h3sc_scene_meta(project_id, 1, {"d_premium_profile": "d_premium_plus"})
        target_meta = video_maker._load_h3sc_scene_meta(project_id, 1)
        captured = {}

        class _FakeComfy:
            def get_h3_d_premium_profile(self, name):
                return {"upscale_scale": 2.0, "pass2_denoise": 0.25, "pass2_steps": 4, "crf": 15} if name else None

            def render_h3_twopass_finalize(self, **kwargs):
                captured.update(kwargs)
                with open(kwargs["dest_path"], "wb") as f:
                    f.write(b"crf10_final")
                return True, kwargs["dest_path"]

        with (
            patch.object(video_maker, "_get_comfy", return_value=_FakeComfy()),
            patch.object(video_maker, "_h3sc_trim_clip_exact", return_value=False),
            patch.object(video_maker, "concat_segments"),
        ):
            video_maker._h3sc_finalize_worker(
                project_id=project_id,
                targets=[target_meta],
                upscale_scale=2.0,
                denoise=0.30,
                crf=10,
                steps_override=None,
                use_latent_upscaler=True,
                keep_draft_audio=False,
                plato_key="",
                master_audio="",
                master_audio_start=0.0,
                project_dir=proj_dir,
            )

        self.assertEqual(captured["crf"], 10)

    def test_collect_final_chain_ignores_orphaned_trimmed_without_final_mp4(self):
        project_id = "orphan_trim_v5"
        _proj_dir, paths = self._setup_project(project_id, scene_count=5)
        # Remove finals/s005_final.mp4 while leaving latents/scene_005.final_trimmed.mp4 behind
        s5_final = os.path.join(paths["finals"], video_maker.sanitize_video_title(f"{project_id}_s005_final", default_prefix="h3sc_s005_final"))
        if os.path.isfile(s5_final):
            os.remove(s5_final)
        # Also remove scene 4 final + trimmed
        s4_final = os.path.join(paths["finals"], video_maker.sanitize_video_title(f"{project_id}_s004_final", default_prefix="h3sc_s004_final"))
        s4_trim = os.path.join(paths["latents"], "scene_004.final_trimmed.mp4")
        for fp in (s4_final, s4_trim):
            if os.path.isfile(fp):
                os.remove(fp)

        collected = video_maker._h3sc_collect_final_chain_inputs(project_id, paths)
        basenames = [os.path.basename(p) for p in collected]
        self.assertEqual(
            basenames,
            [
                "scene_001.final_trimmed.mp4",
                "scene_002.final_trimmed.mp4",
                "scene_003.final_trimmed.mp4",
            ],
        )
        self.assertEqual(video_maker._h3sc_collect_final_chain_indices(project_id, paths), [1, 2, 3])

    def test_execute_with_pdd_acc_retry_swaps_ref2va_to_fl2va(self):
        from unittest.mock import patch

        client = _FakeTwoPassComfy({"MiniMaxH3PDDAccApply"})
        wf = {
            "pdd_acc": {
                "class_type": "MiniMaxH3PDDAccApply",
                "inputs": {"pdd_file": "MiniMax-H3-Ref2VA-Acc-8Step.safetensors"},
            }
        }
        calls = {"wait": 0}

        def _fake_wait(prompt_id, **kwargs):
            calls["wait"] += 1
            if calls["wait"] == 1:
                raise RuntimeError(
                    "ValueError: MiniMaxH3PDDAccApply: MiniMax-H3-Ref2VA-Acc-8Step.safetensors "
                    "is a REF2VA distill but the loaded UNET is the fl2va trunk"
                )
            return [{"filename": "ok.mp4"}]

        with (
            patch.object(client, "queue_prompt", side_effect=["p1", "p2"]),
            patch.object(client, "wait_for_completion", side_effect=_fake_wait),
            patch.object(
                client,
                "resolve_obvpm_pdd_acc",
                return_value={"param_name": "pdd_file", "file": "MiniMax-H3-FL2VA-Acc-8Step.safetensors"},
            ),
        ):
            outs = client._execute_with_pdd_acc_retry(wf, timeout=60)

        self.assertEqual(calls["wait"], 2)
        self.assertEqual(wf["pdd_acc"]["inputs"]["pdd_file"], "MiniMax-H3-FL2VA-Acc-8Step.safetensors")
        self.assertEqual(outs, [{"filename": "ok.mp4"}])

    def test_finalize_worker_prefers_explicit_scene_durations_over_meta_duration(self):
        from unittest.mock import patch

        project_id = "explicit_trim_dur_test"
        proj_dir, paths = self._setup_project(project_id, scene_count=1)
        meta = video_maker._load_h3sc_scene_meta(project_id, 1)
        meta["duration"] = 7.0
        video_maker._save_h3sc_scene_meta(project_id, 1, meta)
        target_meta = video_maker._load_h3sc_scene_meta(project_id, 1)

        trim_calls = []

        def _fake_trim(src, dst, start_sec, duration_sec):
            trim_calls.append((start_sec, duration_sec))
            with open(dst, "wb") as f:
                f.write(b"fake-trimmed-mp4")
            return True

        class _FakeComfy:
            def get_h3_d_premium_profile(self, name):
                return None

            def render_h3_twopass_finalize(self, **kwargs):
                with open(kwargs["dest_path"], "wb") as f:
                    f.write(b"fake-final-mp4")
                return True, kwargs["dest_path"]

        with (
            patch.object(video_maker, "_get_comfy", return_value=_FakeComfy()),
            patch.object(video_maker, "_h3sc_trim_clip_exact", side_effect=_fake_trim),
        ):
            video_maker._h3sc_finalize_worker(
                project_id=project_id,
                targets=[target_meta],
                upscale_scale=2.0,
                denoise=0.3,
                crf=12,
                steps_override=None,
                use_latent_upscaler=True,
                keep_draft_audio=True,
                plato_key="",
                master_audio="",
                master_audio_start=0.0,
                project_dir=proj_dir,
                scene_durations={1: 6.0},
            )

        self.assertEqual(len(trim_calls), 1)
        self.assertAlmostEqual(trim_calls[0][1], 6.0, places=3)
        saved_meta = video_maker._load_h3sc_scene_meta(project_id, 1)
        self.assertAlmostEqual(float(saved_meta.get("trim_duration") or 0.0), 6.0, places=3)


if __name__ == "__main__":
    unittest.main()
