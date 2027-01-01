"""Unit tests for Clean-Room H3 scene continuation, native upscaler preference,
continuity prompt preservation, and lyrics timeline alignment.
"""

import os
import tempfile
import unittest
from unittest.mock import patch

from modules import video_maker
from modules.video_comfy import ComfyClient


class _FakeSceneComfy(ComfyClient):
    """Offline ComfyClient stub with configurable node availability."""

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


class TestNativeH3UpscalerPreference(unittest.TestCase):
    BASE_NODES = {
        "SaveLatent",
        "LoadLatent",
        "VAEDecode",
        "VAEDecodeAudio",
        "VHS_VideoCombine",
        "MiniMaxH3SigmaShift",
        "MiniMaxH3ImageToVideo",
    }

    def test_prefers_native_comfy_upscaler_over_third_party(self):
        client = _FakeSceneComfy(
            self.BASE_NODES
            | {
                "LatentUpscaleModelLoader",
                "MiniMaxH3LatentUpscaleWithModel",
                "MinimaxH3LatentUpscaler3D",
                "LatentUpscaleBy",
            }
        )
        wf = client.build_h3_twopass_finalize_workflow(
            latent_filename="scene_001.pass1.latent",
            prompt="snowy forest medium shot",
            duration=4.0,
            fps=24,
            width=832,
            height=480,
            upscale_scale=1.5,
            draft_id="sc_01",
        )
        self.assertEqual(wf["tp_latent_up_loader"]["class_type"], "LatentUpscaleModelLoader")
        self.assertEqual(wf["tp_latent_up"]["class_type"], "MiniMaxH3LatentUpscaleWithModel")
        self.assertEqual(wf["tp_latent_up"]["inputs"]["model"], ["tp_latent_up_loader", 0])
        self.assertEqual(wf["tp_latent_up"]["inputs"]["samples"], ["tp_load_latent", 0])
        self.assertEqual(wf["9"]["inputs"]["latent_image"], ["tp_latent_up", 0])


class TestSceneContinuationWorkflow(unittest.TestCase):
    BASE_NODES = {
        "SaveLatent",
        "LoadLatent",
        "VAEDecode",
        "VAEDecodeAudio",
        "VHS_VideoCombine",
        "MiniMaxH3SigmaShift",
        "MiniMaxH3ImageToVideo",
        "LTXVSeparateAVLatent",
        "LTXVConcatAVLatent",
        "SetLatentNoiseMask",
        "LoadImageMask",
    }

    def test_compute_tail_padding_frames_aligns_to_h3_grid(self):
        res = ComfyClient.compute_tail_padding_frames(duration=4.0, fps=24, overlap_frames=13, temporal_stride=4)
        self.assertEqual(res["requested_frames"], 96)
        self.assertEqual(res["overlap_frames"], 13)
        self.assertEqual((res["aligned_frames"] - 1) % 4, 0)
        self.assertGreaterEqual(res["aligned_frames"], 96 + 13)
        self.assertEqual(res["tail_padding_frames"], res["aligned_frames"] - (96 + 13))

    def test_scene_continuation_loads_predecessor_and_applies_mask(self):
        client = _FakeSceneComfy(self.BASE_NODES)
        wf = client.build_h3_scene_continuation_workflow(
            prompt="<Character 1> walks slowly toward the ridge",
            predecessor_latent_filename="tA_H3Scenes/frozen/scene_001.pass1.latent",
            predecessor_audio_latent_filename="tA_H3Scenes/frozen/scene_001.pass1.audio.latent",
            scene_index=2,
            project_id="frozen",
            duration=4.0,
            fps=24,
            noise_mask_filename="mask_002.png",
        )
        self.assertEqual(wf["sc_load_prev_latent"]["class_type"], "LoadLatent")
        self.assertEqual(wf["sc_load_mask"]["class_type"], "LoadImageMask")
        self.assertEqual(wf["sc_apply_mask"]["class_type"], "SetLatentNoiseMask")
        self.assertEqual(wf["sc_load_prev_audio"]["class_type"], "LoadLatent")
        self.assertEqual(wf["sc_concat_av"]["class_type"], "LTXVConcatAVLatent")
        self.assertEqual(wf["9"]["inputs"]["latent_image"], ["sc_concat_av", 0])
        self.assertEqual(wf["sc_sep_av"]["class_type"], "LTXVSeparateAVLatent")
        self.assertIn("scene_002.pass1", wf["sc_save_latent"]["inputs"]["filename_prefix"])
        self.assertIn("scene_002.pass1.audio", wf["sc_save_audio_latent"]["inputs"]["filename_prefix"])

    def test_scene_1_starts_fresh_without_predecessor(self):
        client = _FakeSceneComfy(self.BASE_NODES)
        wf = client.build_h3_scene_continuation_workflow(
            prompt="Opening shot",
            scene_index=1,
            project_id="frozen",
            duration=4.0,
        )
        self.assertNotIn("sc_load_prev_latent", wf)
        self.assertIn("scene_001.pass1", wf["sc_save_latent"]["inputs"]["filename_prefix"])

    def test_tail_guide_continuation_activates_when_nodes_present(self):
        client = _FakeSceneComfy(
            self.BASE_NODES
            | {
                "MiniMaxH3GuidedContinuationWindow",
                "MiniMaxH3LatentTailGuide",
            }
        )
        wf = client.build_h3_scene_continuation_workflow(
            prompt="Continuous tracking shot",
            predecessor_latent_filename="tA_H3Scenes/frozen/scene_001.pass1.latent",
            predecessor_audio_latent_filename="tA_H3Scenes/frozen/scene_001.pass1.audio.latent",
            scene_index=2,
            project_id="frozen",
            duration=4.0,
            fps=24,
            overlap_frames=13,
            use_target_duration_latent=False,
        )
        self.assertEqual(wf["sc_cont_window"]["class_type"], "MiniMaxH3GuidedContinuationWindow")
        self.assertEqual(wf["sc_tail_guide"]["class_type"], "MiniMaxH3LatentTailGuide")
        self.assertEqual(wf["9"]["inputs"]["latent_image"], ["sc_cont_window", 0])
        self.assertEqual(wf["9"]["inputs"]["positive"], ["sc_tail_guide", 0])
        self.assertEqual(wf["sc_cont_window"]["inputs"]["previous_av_latent"], ["sc_concat_av", 0])

    def test_align_h3_audio_latent_safetensors_trim_and_pad(self):
        import json
        import struct

        def _write_fake_audio_latent(path: str, t_len: int):
            shape = [1, 2, 2, t_len]
            values = [float(r * 1000 + i) for r in range(4) for i in range(t_len)]
            payload = struct.pack(f"<{len(values)}f", *values)
            hdr = {
                "__metadata__": {"prompt": "test"},
                "latent_format_version_0": {"dtype": "F32", "shape": [0], "data_offsets": [0, 0]},
                "latent_tensor": {"dtype": "F32", "shape": shape, "data_offsets": [0, len(payload)]},
            }
            hb = json.dumps(hdr, separators=(",", ":")).encode("utf-8")
            with open(path, "wb") as f:
                f.write(struct.pack("<Q", len(hb)))
                f.write(hb)
                f.write(payload)

        def _read_fake_audio_latent(path: str):
            with open(path, "rb") as f:
                hl = struct.unpack("<Q", f.read(8))[0]
                hdr = json.loads(f.read(hl).decode("utf-8"))
                raw = f.read()
            shape = hdr["latent_tensor"]["shape"]
            s0, e0 = hdr["latent_tensor"]["data_offsets"]
            vals = list(struct.unpack(f"<{(e0 - s0) // 4}f", raw[s0:e0]))
            return hdr, shape, vals

        with tempfile.TemporaryDirectory() as td:
            src_long = os.path.join(td, "long.latent")
            dst_trim = os.path.join(td, "trim.latent")
            _write_fake_audio_latent(src_long, 859)
            ok, msg = ComfyClient._align_h3_audio_latent_safetensors(src_long, dst_trim, 858)
            self.assertTrue(ok, msg)
            hdr, shape, vals = _read_fake_audio_latent(dst_trim)
            self.assertEqual(shape, [1, 2, 2, 858])
            self.assertEqual(hdr["__metadata__"]["prompt"], "test")
            self.assertEqual(vals[:858], [float(i) for i in range(858)])
            self.assertEqual(vals[858 : 858 * 2], [float(1000 + i) for i in range(858)])

            dst_pad = os.path.join(td, "pad.latent")
            _write_fake_audio_latent(dst_trim, 291)
            ok2, msg2 = ComfyClient._align_h3_audio_latent_safetensors(dst_trim, dst_pad, 292)
            self.assertTrue(ok2, msg2)
            _, shape2, vals2 = _read_fake_audio_latent(dst_pad)
            self.assertEqual(shape2, [1, 2, 2, 292])
            self.assertEqual(vals2[290], vals2[291])

    def test_render_h3_scene_draft_retries_with_aligned_audio_latent(self):
        import json
        import struct

        client = _FakeSceneComfy(
            self.BASE_NODES
            | {
                "MiniMaxH3GuidedContinuationWindow",
                "MiniMaxH3LatentTailGuide",
            }
        )
        with tempfile.TemporaryDirectory() as td:
            prev_vid = os.path.join(td, "scene_001.pass1.latent")
            prev_aud = os.path.join(td, "scene_001.pass1.audio.latent")
            dest_vid = os.path.join(td, "scene_002.pass1.latent")
            dest_aud = os.path.join(td, "scene_002.pass1.audio.latent")
            dest_mp4 = os.path.join(td, "scene_002.draft.mp4")

            with open(prev_vid, "wb") as f:
                f.write(b"fake-vid")

            shape = [1, 2, 2, 859]
            payload = struct.pack(f"<{4 * 859}f", *([0.5] * (4 * 859)))
            hdr = {
                "__metadata__": {"prompt": "test"},
                "latent_format_version_0": {"dtype": "F32", "shape": [0], "data_offsets": [0, 0]},
                "latent_tensor": {"dtype": "F32", "shape": shape, "data_offsets": [0, len(payload)]},
            }
            hb = json.dumps(hdr, separators=(",", ":")).encode("utf-8")
            with open(prev_aud, "wb") as f:
                f.write(struct.pack("<Q", len(hb)))
                f.write(hb)
                f.write(payload)

            staged_calls = []
            aligned_shapes = []

            def _fake_stage(src_path, target_name, configured_comfy_dir=""):
                staged_calls.append((src_path, target_name, configured_comfy_dir))
                if "_aligned_858.audio.latent" in target_name:
                    with open(src_path, "rb") as rf:
                        hl = struct.unpack("<Q", rf.read(8))[0]
                        rh = json.loads(rf.read(hl).decode("utf-8"))
                    aligned_shapes.append(rh["latent_tensor"]["shape"])
                return True, target_name

            exec_calls = []

            def _fake_exec(wf, **_kwargs):
                exec_calls.append(wf["sc_load_prev_audio"]["inputs"]["latent"])
                if len(exec_calls) == 1:
                    raise RuntimeError(
                        "ComfyUI Ausführungsfehler in Node 'MiniMaxH3GuidedContinuationWindow' "
                        "(#sc_cont_window): ValueError previous_av_latent audio temporal length "
                        "must be 858 for 515 frames, got 859"
                    )
                return {}

            with (
                patch.object(client, "is_alive", return_value=True),
                patch.object(client, "_get_node_spec", return_value={}),
                patch.object(client, "stage_latent_to_comfy", side_effect=_fake_stage),
                patch.object(client, "_execute_with_pdd_acc_retry", side_effect=_fake_exec),
            ):
                ok, res = client.render_h3_scene_draft(
                    prompt="Continue shot",
                    duration=4.0,
                    fps=24,
                    width=832,
                    height=480,
                    seed=12345,
                    preview_dest_path=dest_mp4,
                    latent_dest_path=dest_vid,
                    audio_latent_dest_path=dest_aud,
                    predecessor_latent_path=prev_vid,
                    predecessor_audio_latent_path=prev_aud,
                    scene_index=2,
                    project_id="wotan_test",
                    configured_comfy_dir=r"Z:\ComfyUI",
                )

            self.assertEqual(len(exec_calls), 2)
            self.assertIn("_aligned_858.audio.latent", exec_calls[1])
            self.assertEqual(aligned_shapes, [[1, 2, 2, 858]])
            self.assertEqual(staged_calls[-1][2], r"Z:\ComfyUI")
            # No video artifact returned from empty mock {}, so ok is False at artifact download step, NOT AttributeError
            self.assertIsInstance(ok, bool)
            self.assertNotIn("AttributeError", str(res))
            self.assertNotIn("_stage_latent_to_comfy_input", str(res))

    def test_tail_guide_drops_first_frame_opening_guide_in_i2v_mode(self):
        client = _FakeSceneComfy(
            self.BASE_NODES
            | {
                "MiniMaxH3GuidedContinuationWindow",
                "MiniMaxH3LatentTailGuide",
            }
        )
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
            tf.write(b"\x89PNG\r\n\x1a\n")
            ff_path = tf.name
        try:
            with patch.object(client, "upload_image", return_value="prev_last.png") as up_mock:
                wf = client.build_h3_scene_continuation_workflow(
                    prompt="Continuous tracking shot",
                    predecessor_latent_filename="tA_H3Scenes/frozen/scene_001.pass1.latent",
                    scene_index=2,
                    project_id="frozen",
                    duration=4.0,
                    fps=24,
                    overlap_frames=13,
                    first_frame_path=ff_path,
                    image_mode="first_frame",
                    use_target_duration_latent=False,
                )
            self.assertEqual(wf["sc_tail_guide"]["class_type"], "MiniMaxH3LatentTailGuide")
            self.assertNotIn("first_frame", wf["7"]["inputs"])
            up_mock.assert_not_called()
        finally:
            if os.path.exists(ff_path):
                os.remove(ff_path)

    def test_tail_guide_skips_refpack_first_frame_add_guide(self):
        client = _FakeSceneComfy(
            self.BASE_NODES
            | {
                "MiniMaxH3GuidedContinuationWindow",
                "MiniMaxH3LatentTailGuide",
                "MiniMaxH3AddGuide",
                "BExplainsLoadRefPack",
                "BExplainsAddRefPack",
                "BExplainsRefPackToH3",
            }
        )
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
            tf.write(b"\x89PNG\r\n\x1a\n")
            ff_path = tf.name
        try:
            with patch.object(client, "upload_image", return_value="prev_last.png") as up_mock:
                wf = client.build_h3_scene_continuation_workflow(
                    prompt="Viking warrior walking",
                    predecessor_latent_filename="tA_H3Scenes/frozen/scene_001.pass1.latent",
                    scene_index=2,
                    project_id="frozen",
                    duration=4.0,
                    fps=24,
                    overlap_frames=13,
                    first_frame_path=ff_path,
                    refpacks=[{"filename": "brunhilda_look.safetensors", "role": "character"}],
                    use_target_duration_latent=False,
                )
            self.assertEqual(wf["sc_tail_guide"]["class_type"], "MiniMaxH3LatentTailGuide")
            self.assertNotIn("sc_add_guide_av", wf)
            up_mock.assert_not_called()
        finally:
            if os.path.exists(ff_path):
                os.remove(ff_path)

    def test_tail_guide_keeps_reference_mode_images(self):
        client = _FakeSceneComfy(
            self.BASE_NODES
            | {
                "MiniMaxH3GuidedContinuationWindow",
                "MiniMaxH3LatentTailGuide",
                "MiniMaxH3ReferenceToVideo",
            }
        )
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
            tf.write(b"\x89PNG\r\n\x1a\n")
            ref_path = tf.name
        try:
            with patch.object(client, "upload_image", return_value="ref_002.png"):
                wf = client.build_h3_scene_continuation_workflow(
                    prompt="Character continues singing",
                    predecessor_latent_filename="tA_H3Scenes/frozen/scene_001.pass1.latent",
                    scene_index=2,
                    project_id="frozen",
                    duration=4.0,
                    fps=24,
                    overlap_frames=13,
                    first_frame_path=ref_path,
                    image_mode="reference",
                    use_target_duration_latent=False,
                )
            self.assertEqual(wf["7"]["class_type"], "MiniMaxH3ReferenceToVideo")
            self.assertIn("ref_images.ref_image_0", wf["7"]["inputs"])
            self.assertEqual(wf["sc_tail_guide"]["class_type"], "MiniMaxH3LatentTailGuide")
        finally:
            if os.path.exists(ref_path):
                os.remove(ref_path)

    def test_refpacks_anchors_first_frame_and_audio_via_add_guide(self):
        client = _FakeSceneComfy(
            self.BASE_NODES
            | {
                "MiniMaxH3AddGuide",
                "LoadAudio",
                "BExplainsLoadRefPack",
                "BExplainsAddRefPack",
                "BExplainsRefPackToH3",
            }
        )
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
            tf.write(b"\x89PNG\r\n\x1a\n")
            ff_path = tf.name
        try:
            with patch.object(client, "upload_image", return_value="anchor_008.png"):
                wf = client.build_h3_scene_continuation_workflow(
                    prompt="Viking warrior singing",
                    scene_index=8,
                    project_id="frozen",
                    duration=5.0,
                    first_frame_path=ff_path,
                    refpacks=[{"filename": "brunhilda_look.safetensors", "role": "character"}],
                    audio_ref_filename="scene_008_vocal.wav",
                    use_target_duration_latent=True,
                )
            self.assertEqual(wf["sc_add_guide_av"]["class_type"], "MiniMaxH3AddGuide")
            inputs = wf["sc_add_guide_av"]["inputs"]
            self.assertEqual(inputs["frame_idx"], 0)
            self.assertEqual(inputs["image"], ["sc_ff_guide_scale", 0])
            self.assertEqual(inputs["audio"], ["sc_ref_audio", 0])
            self.assertIn("vae", inputs)
            self.assertIn("audio_vae", inputs)
            self.assertEqual(wf["9"]["inputs"]["positive"], ["sc_add_guide_av", 0])
        finally:
            if os.path.exists(ff_path):
                os.remove(ff_path)


class TestSceneContinuationStoreAndAIHelpers(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._orig_data_dir = video_maker.DATA_DIR
        video_maker.DATA_DIR = self._tmp.name

    def tearDown(self):
        video_maker.DATA_DIR = self._orig_data_dir
        self._tmp.cleanup()

    def test_predecessor_check_returns_missing_error_when_absent(self):
        res1 = video_maker._check_h3sc_predecessor("demo", 1)
        self.assertTrue(res1["ok"])

        res2 = video_maker._check_h3sc_predecessor("demo", 2)
        self.assertFalse(res2["ok"])
        self.assertEqual(res2["code"], "PREDECESSOR_MISSING")

        lat_file = os.path.join(self._tmp.name, "scene_001.pass1.latent")
        with open(lat_file, "wb") as f:
            f.write(b"fake-latent")
        video_maker._save_h3sc_scene_meta("demo", 1, {"pass1_latent": lat_file, "tail_padding_frames": 2})

        res2_ok = video_maker._check_h3sc_predecessor("demo", 2)
        self.assertTrue(res2_ok["ok"])
        self.assertEqual(res2_ok["tail_padding_frames"], 2)

    def test_continuity_prompt_preserves_character_tags(self):
        with patch.object(
            video_maker,
            "analyze_image_prompt",
            return_value=("Medium shot continuing smoothly in snowlight.", "MockVLM"),
        ):
            out, prov, tag_info = video_maker.build_continuation_prompt_from_last_frame(
                last_frame_path="dummy.png",
                next_scene_intent="<Character 1> slowly turns toward the fire",
                hold_seconds=0.5,
            )
        self.assertEqual(prov, "MockVLM")
        self.assertIsNotNone(out)
        self.assertIn("<Character 1>", out)
        self.assertIn("preserved", tag_info)

    def test_align_lyrics_timeline_clamps_to_bounds(self):
        lines = [
            "Short",
            "This is a significantly longer lyric line for the chorus section",
            "Another medium verse line",
            "Final line fades out",
        ]
        timeline = video_maker.align_lyrics_timeline(lines, audio_duration=24.0, min_dur=3.5, max_dur=10.0)
        self.assertEqual(len(timeline), 4)
        for item in timeline:
            self.assertGreaterEqual(item["duration"], 3.5)
            self.assertLessEqual(item["duration"], 10.0)
        self.assertAlmostEqual(timeline[-1]["end"], sum(x["duration"] for x in timeline), places=2)

    def test_isolate_vocals_audio_melband_and_fallback(self):
        client = ComfyClient(base_url="http://127.0.0.1:8188")
        with tempfile.TemporaryDirectory() as td:
            src_mp3 = os.path.join(td, "song.mp3")
            out_wav = os.path.join(td, "vocals.wav")
            with open(src_mp3, "wb") as f:
                f.write(b"ID3")

            # Case 1: no separation nodes installed -> clean False with message
            with (
                patch.object(client, "is_alive", return_value=True),
                patch.object(client, "check_node_exists", side_effect=lambda n: n in ("LoadAudio", "SaveAudio")),
            ):
                ok, msg = client.isolate_vocals_audio(src_mp3, out_wav)
                self.assertFalse(ok)
                self.assertIn("MelBandRoFormer", msg)

            # Case 2: MelBandRoFormer preferred when installed
            queued = []

            def _fake_queue(wf):
                queued.append(wf)
                return "pid_iso"

            def _fake_dl(item, dest):
                with open(dest, "wb") as f:
                    f.write(b"RIFFWAVE")
                return True

            with (
                patch.object(client, "is_alive", return_value=True),
                patch.object(
                    client,
                    "check_node_exists",
                    side_effect=lambda n: n in ("LoadAudio", "SaveAudio", "MelBandRoFormerModelLoader", "MelBandRoFormerSampler"),
                ),
                patch.object(
                    client,
                    "_request",
                    return_value={
                        "MelBandRoFormerModelLoader": {
                            "input": {"required": {"model_name": [["mel_band_roformer_vocals_fp16.safetensors"]]}}
                        }
                    },
                ),
                patch.object(client, "upload_audio", return_value="song.mp3"),
                patch.object(client, "queue_prompt", side_effect=_fake_queue),
                patch.object(client, "wait_for_completion", return_value=[]),
                patch.object(
                    client,
                    "get_history",
                    return_value={"pid_iso": {"outputs": {"va_save": {"audio": [{"filename": "tA_Vocals.wav", "subfolder": "", "type": "output"}]}}}},
                ),
                patch.object(client, "_download_comfy_artifact", side_effect=_fake_dl),
            ):
                ok, res = client.isolate_vocals_audio(src_mp3, out_wav)
                self.assertTrue(ok, res)
                self.assertEqual(res, out_wav)
                self.assertEqual(queued[0]["va_sep"]["class_type"], "MelBandRoFormerSampler")
                self.assertEqual(queued[0]["va_save"]["inputs"]["audio"], ["va_sep", 0])

            # Case 3: AudioSeparation (Demucs) fallback uses vocals output slot 3
            queued.clear()
            with (
                patch.object(client, "is_alive", return_value=True),
                patch.object(
                    client,
                    "check_node_exists",
                    side_effect=lambda n: n in ("LoadAudio", "SaveAudio", "AudioSeparation"),
                ),
                patch.object(client, "upload_audio", return_value="song.mp3"),
                patch.object(client, "queue_prompt", side_effect=_fake_queue),
                patch.object(client, "wait_for_completion", return_value=[]),
                patch.object(
                    client,
                    "get_history",
                    return_value={"pid_iso": {"outputs": {"va_save": {"audio": [{"filename": "tA_Vocals2.wav", "subfolder": "", "type": "output"}]}}}},
                ),
                patch.object(client, "_download_comfy_artifact", side_effect=_fake_dl),
            ):
                ok, res = client.isolate_vocals_audio(src_mp3, out_wav)
                self.assertTrue(ok, res)
                self.assertEqual(queued[0]["va_sep"]["class_type"], "AudioSeparation")
                self.assertEqual(queued[0]["va_save"]["inputs"]["audio"], ["va_sep", 3])

    def test_render_draft_scene_gt1_without_predecessor_when_from_prev_false(self):
        client = ComfyClient(base_url="http://127.0.0.1:8188")
        with tempfile.TemporaryDirectory() as tmp:
            prev_mp4 = os.path.join(tmp, "out.mp4")
            lat_out = os.path.join(tmp, "s2.pass1.latent")
            captured = {}

            def _fake_build(**kwargs):
                captured.update(kwargs)
                return {"1": {"class_type": "Dummy"}}

            def _fake_dl(item, dest):
                with open(dest, "wb") as f:
                    f.write(b"ok")
                return True

            with (
                patch.object(client, "is_alive", return_value=True),
                patch.object(client, "check_h3_twopass_prerequisites", return_value={"ok": True, "missing_nodes": []}),
                patch.object(client, "has_h3_tail_guide_nodes", return_value=True),
                patch.object(client, "build_h3_scene_continuation_workflow", side_effect=_fake_build),
                patch.object(client, "queue_prompt", return_value="pid_fresh_s2"),
                patch.object(
                    client,
                    "wait_for_completion",
                    return_value=[
                        {"filename": "s2.mp4", "subfolder": "", "type": "output"},
                        {"filename": "s2.pass1.latent", "subfolder": "", "type": "output"},
                    ],
                ),
                patch.object(client, "_download_comfy_artifact", side_effect=_fake_dl),
            ):
                # Hard cut (from_prev=False): overlap_frames=0 and empty predecessor_latent_path must succeed
                ok, res = client.render_h3_scene_draft(
                    project_id="frozen",
                    scene_index=2,
                    prompt="Crewed Viking longship",
                    duration=6.0,
                    fps=24,
                    width=960,
                    height=544,
                    seed=123,
                    preview_dest_path=prev_mp4,
                    latent_dest_path=lat_out,
                    predecessor_latent_path="",
                    overlap_frames=0,
                )
                self.assertTrue(ok, res)
                self.assertEqual(res["continuation_mode"], "fresh")
                self.assertEqual(res["timing"]["overlap_frames"], 0)
                self.assertEqual(res["timing"]["trim_prefix_frames"], 0)
                self.assertEqual(captured["predecessor_latent_filename"], "")
                self.assertEqual(captured["overlap_frames"], 0)

                # Chained scene (from_prev=True): overlap_frames>0 without predecessor must still fail
                ok_fail, msg_fail = client.render_h3_scene_draft(
                    project_id="frozen",
                    scene_index=2,
                    prompt="Continued shot",
                    duration=6.0,
                    fps=24,
                    width=960,
                    height=544,
                    seed=123,
                    preview_dest_path=prev_mp4,
                    latent_dest_path=lat_out,
                    predecessor_latent_path="",
                    overlap_frames=22,
                )
                self.assertFalse(ok_fail)
                self.assertIn("PREDECESSOR_MISSING", msg_fail)

    def test_exact_audio_latent_lock_and_17k5_snap(self):
        client = _FakeSceneComfy(
            {
                "SaveLatent",
                "LoadLatent",
                "VAEDecode",
                "VAEDecodeAudio",
                "VAEEncodeAudio",
                "VHS_VideoCombine",
                "MiniMaxH3SigmaShift",
                "MiniMaxH3ImageToVideo",
                "MiniMaxH3AddGuide",
                "LoadAudio",
                "LTXVSeparateAVLatent",
                "LTXVConcatAVLatent",
                "SetLatentNoiseMask",
                "SolidMask",
            }
        )
        wf = client.build_h3_scene_continuation_workflow(
            prompt="Viking woman singing",
            scene_index=5,
            project_id="frozen",
            duration=5.0,
            fps=24,
            overlap_frames=0,
            audio_ref_filename="scene_005.vocal_slice.wav",
            use_target_duration_latent=True,
        )
        self.assertEqual(wf["7"]["inputs"]["length"], 124)
        self.assertEqual(wf["sc_enc_guide_audio"]["class_type"], "VAEEncodeAudio")
        self.assertEqual(wf["sc_aud_lock_mask"]["inputs"]["value"], 0.0)
        self.assertEqual(wf["sc_lock_guide_audio"]["class_type"], "SetLatentNoiseMask")
        self.assertEqual(wf["sc_concat_locked_av"]["class_type"], "LTXVConcatAVLatent")
        self.assertEqual(wf["9"]["inputs"]["latent_image"], ["sc_concat_locked_av", 0])

    def test_scene_preview_prefers_draft_when_final_is_stale(self):
        js_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "web",
            "video_module.js",
        )
        with open(js_path, "r", encoding="utf-8") as f:
            js_src = f.read()
        self.assertIn('const isFinalCurrent = !!(m?.final_url && m?.status === "finalized");', js_src)
        self.assertIn("const primaryUrl = isFinalCurrent ? m.final_url : (m?.preview_url || m?.final_url || \"\");", js_src)
        self.assertIn("resolveScenePreview(forcedScene)", js_src)
        self.assertIn("resolveScenePreview(firstAvail)", js_src)
        self.assertNotIn("const fUrl = forcedScene.final_url || forcedScene.preview_url;", js_src)

        py_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "modules",
            "video_maker.py",
        )
        with open(py_path, "r", encoding="utf-8") as f:
            py_src = f.read()
        self.assertIn('"final_take_id": int(meta.get("active_take") or 0),', py_src)

    def test_delete_scene_removes_files_and_respects_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            h3_root = os.path.join(tmp, "h3_scene_chains")
            out_dir = os.path.join(tmp, "output")
            os.makedirs(h3_root, exist_ok=True)
            os.makedirs(out_dir, exist_ok=True)
            with (
                patch.object(video_maker, "_h3sc_root", return_value=h3_root),
                patch.object(video_maker, "get_output_dir", return_value=out_dir),
            ):
                proj = "del_test"
                p_dir = video_maker._h3sc_project_dir(proj, create=True)
                lat1 = os.path.join(p_dir, "scene_001.pass1.latent")
                prev1 = os.path.join(out_dir, "scene_001_draft.mp4")
                trim1 = os.path.join(p_dir, "scene_001.draft_trimmed.mp4")
                chain_name = video_maker.sanitize_video_title(f"{proj}_draft_chain", default_prefix="h3sc_draft_chain")
                chain_path = os.path.join(out_dir, chain_name)
                for fp in (lat1, prev1, trim1, chain_path):
                    with open(fp, "wb") as f:
                        f.write(b"x")
                video_maker._save_h3sc_scene_meta(
                    proj,
                    1,
                    {
                        "scene_index": 1,
                        "pass1_latent": lat1,
                        "preview_file": os.path.basename(prev1),
                        "active_take": 1,
                        "takes": [{"take_id": 1, "pass1_latent": lat1, "preview_file": os.path.basename(prev1)}],
                        "approved": True,
                    },
                )
                ok_app, err_app = video_maker._h3sc_delete_scene(proj, 1)
                self.assertFalse(ok_app)
                self.assertIn("SCENE_APPROVED", str(err_app))
                self.assertTrue(os.path.isfile(lat1))

                video_maker._save_h3sc_scene_meta(proj, 1, {"approved": False})
                ok_del, res = video_maker._h3sc_delete_scene(proj, 1)
                self.assertTrue(ok_del)
                self.assertEqual(res["deleted_scene"], 1)
                self.assertEqual(res["remaining_scenes"], 0)
                self.assertFalse(os.path.isfile(lat1))
                self.assertFalse(os.path.isfile(prev1))
                self.assertFalse(os.path.isfile(trim1))
                self.assertFalse(os.path.isfile(chain_path))
                self.assertIsNone(video_maker._load_h3sc_scene_meta(proj, 1))

                ok_missing, _ = video_maker._h3sc_delete_scene(proj, 99)
                self.assertFalse(ok_missing)


if __name__ == "__main__":
    unittest.main()
