import json
import os
import tempfile
import unittest
from unittest.mock import patch

from modules.video_comfy import ComfyClient, EclipseWorkflowConverter
from modules.video_maker import build_srt_from_text, burn_subtitles_ffmpeg
from modules.video_stitcher import _escape_ffmpeg_filter_path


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
                wf_legacy = client.build_lipsync_workflow(img, aud, "hello", turbo=True, lipsync_backend="eclipse")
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
                wf_modern = client.build_lipsync_workflow(img, aud, "hello", turbo=True, lipsync_backend="eclipse")
                self.assertIn("h3_core_unet", wf_modern)
                self.assertIn("h3_core_clip", wf_modern)
                self.assertTrue(
                    any(v.get("class_type") == "MiniMax H3 Audio Timeline Planner V2 [Eclipse]" for v in wf_modern.values() if isinstance(v, dict))
                )
                for node in wf_modern.values():
                    if isinstance(node, dict):
                        self.assertNotIn(node.get("class_type"), retired)


class TestLipsyncNativePipeline(unittest.TestCase):
    def _resolved(self):
        return {
            "unet": "minimax_h3_unet.safetensors",
            "clip": "qwen3vl_32b.safetensors",
            "vae": "minimax_h3_video_vae_fp16.safetensors",
            "audio_vae": "minimax_h3_audio_vae_fp16.safetensors",
            "lora": "minimax_h3_turbo_8step.safetensors",
            "audio_encoder": "wav2vec2.safetensors",
        }

    def test_native_workflow_core_nodes_turbo_and_plato_key(self):
        client = ComfyClient(base_url="http://127.0.0.1:8188")
        with tempfile.TemporaryDirectory() as td:
            img1 = os.path.join(td, "p1.png")
            img2 = os.path.join(td, "p2.png")
            aud = os.path.join(td, "a.wav")
            open(img1, "wb").write(b"\x89PNG\r\n\x1a\n")
            open(img2, "wb").write(b"\x89PNG\r\n\x1a\n")
            open(aud, "wb").write(b"RIFF")

            with (
                patch.object(client, "upload_image", side_effect=lambda p: os.path.basename(p)),
                patch.object(client, "upload_audio", return_value="a.wav"),
                patch.object(client, "resolve_minimax_models", return_value=self._resolved()),
                patch.object(client, "check_node_exists", return_value=True),
            ):
                wf = client.build_native_lipsync_workflow(
                    portrait_image_path=img1,
                    second_image_path=img2,
                    audio_path=aud,
                    prompt="A singer in warm studio light",
                    duration=6.0,
                    width=864,
                    height=496,
                    fps=24,
                    turbo=True,
                    plato_key="h3:my_donor_key.safetensors",
                )

        self.assertEqual(wf["1"]["class_type"], "UNETLoader")
        self.assertEqual(wf["2"]["class_type"], "CLIPLoader")
        self.assertEqual(wf["2"]["inputs"]["type"], "minimax")
        self.assertEqual(wf["3"]["class_type"], "VAELoader")
        self.assertEqual(wf["4"]["class_type"], "VAELoader")
        self.assertEqual(wf["1_lora"]["class_type"], "LoraLoaderModelOnly")
        self.assertEqual(wf["h3_plato_key"]["class_type"], "PlatosKeyPatchCLIP")
        self.assertEqual(wf["7_audio"]["class_type"], "LoadAudio")
        self.assertEqual(wf["7"]["class_type"], "MiniMaxH3ReferenceToVideo")
        self.assertEqual(wf["7"]["inputs"]["clip"], ["h3_plato_key", 0])
        self.assertEqual(wf["7"]["inputs"]["ref_images.ref_image_0"], ["5", 0])
        self.assertEqual(wf["7"]["inputs"]["ref_images.ref_image_1"], ["6", 0])
        self.assertEqual(wf["7"]["inputs"]["ref_audios.ref_audio_0"], ["7_audio", 0])
        self.assertEqual(wf["9"]["class_type"], "KSampler")
        self.assertEqual(wf["9"]["inputs"]["steps"], 8)
        self.assertIn("<Picture 1>", wf["7"]["inputs"]["prompt"])
        self.assertIn("<Picture 2>", wf["7"]["inputs"]["prompt"])

        # No Eclipse nodes and no dangling links
        valid_ids = set(wf.keys())
        for nid, node in wf.items():
            self.assertNotIn("[Eclipse]", node.get("class_type", ""))
            for k, v in node.get("inputs", {}).items():
                if isinstance(v, list) and len(v) == 2 and isinstance(v[0], str):
                    self.assertIn(v[0], valid_ids, f"Node {nid}.{k} references missing '{v[0]}'")

    def test_native_workflow_without_turbo_and_vhs_audio_fallback(self):
        client = ComfyClient(base_url="http://127.0.0.1:8188")
        with tempfile.TemporaryDirectory() as td:
            img = os.path.join(td, "p.png")
            aud = os.path.join(td, "a.wav")
            open(img, "wb").write(b"\x89PNG\r\n\x1a\n")
            open(aud, "wb").write(b"RIFF")

            with (
                patch.object(client, "upload_image", return_value="p.png"),
                patch.object(client, "upload_audio", return_value="a.wav"),
                patch.object(client, "resolve_minimax_models", return_value=self._resolved()),
                patch.object(client, "check_node_exists", side_effect=lambda name: name != "LoadAudio"),
            ):
                wf = client.build_native_lipsync_workflow(
                    portrait_image_path=img,
                    audio_path=aud,
                    prompt="Portrait speaking calmly",
                    turbo=False,
                )

        self.assertNotIn("1_lora", wf)
        self.assertNotIn("h3_plato_key", wf)
        self.assertEqual(wf["7_audio"]["class_type"], "VHS_LoadAudio")
        self.assertEqual(wf["7"]["inputs"]["clip"], ["2", 0])
        self.assertEqual(wf["9"]["inputs"]["steps"], 20)

    def test_backend_resolution_auto_native_eclipse(self):
        client = ComfyClient(base_url="http://127.0.0.1:8188")

        # Both available -> auto prefers native
        with patch.object(client, "check_node_exists", return_value=True):
            self.assertEqual(client.resolve_lipsync_backend("auto"), "native")
            self.assertEqual(client.resolve_lipsync_backend("eclipse"), "eclipse")
            self.assertEqual(client.resolve_lipsync_backend("native"), "native")

        # Only Eclipse available -> auto falls back to eclipse
        with patch.object(
            client,
            "check_node_exists",
            side_effect=lambda name: name == "MiniMax H3 Audio Timeline Planner V2 [Eclipse]",
        ):
            self.assertEqual(client.resolve_lipsync_backend("auto"), "eclipse")
            self.assertEqual(client.resolve_lipsync_backend("native"), "native")

    def test_build_lipsync_workflow_auto_uses_native(self):
        client = ComfyClient(base_url="http://127.0.0.1:8188")
        with tempfile.TemporaryDirectory() as td:
            img = os.path.join(td, "p.png")
            aud = os.path.join(td, "a.wav")
            open(img, "wb").write(b"\x89PNG\r\n\x1a\n")
            open(aud, "wb").write(b"RIFF")

            with (
                patch.object(client, "upload_image", return_value="p.png"),
                patch.object(client, "upload_audio", return_value="a.wav"),
                patch.object(client, "resolve_minimax_models", return_value=self._resolved()),
                patch.object(client, "check_node_exists", return_value=True),
            ):
                wf = client.build_lipsync_workflow(img, aud, "hello", turbo=True)

        self.assertEqual(wf["7"]["class_type"], "MiniMaxH3ReferenceToVideo")
        self.assertNotIn("h3_core_unet", wf)

    def test_plan_lipsync_segments_and_frame_alignment(self):
        self.assertEqual(ComfyClient.plan_lipsync_segments(8.0, 10.0), [(0.0, 8.0)])
        segs = ComfyClient.plan_lipsync_segments(25.0, 10.0)
        self.assertEqual(len(segs), 3)
        self.assertAlmostEqual(sum(d for _, d in segs), 25.0, places=2)
        self.assertTrue(all(d <= 10.0 for _, d in segs))

        # Balanced split (12s -> 2x6s, not 10s+2s)
        segs_12 = ComfyClient.plan_lipsync_segments(12.0, 10.0)
        self.assertEqual(segs_12, [(0.0, 6.0), (6.0, 6.0)])

        # H3 17k+5 alignment never shorter than requested duration
        for dur in (1.0, 4.5, 6.0, 10.0):
            frames = ComfyClient.align_h3_frame_count(dur, 24)
            self.assertEqual((frames - 5) % 17, 0)
            self.assertGreaterEqual(frames, dur * 24)

    def test_srt_builder_and_subtitle_ffmpeg_escaping(self):
        plain = "Hallo Welt, das ist ein kurzer Test für die nativen Untertitel im VideoMaker."
        srt = build_srt_from_text(plain, duration=6.0, max_chars_per_cue=40)
        self.assertIn("00:00:00,000 -->", srt)
        self.assertIn("--> 00:00:06,000", srt)

        # Existing SRT should pass through unchanged
        existing = "1\n00:00:00,000 --> 00:00:02,000\nHallo\n"
        self.assertEqual(build_srt_from_text(existing, duration=6.0), existing)

        with tempfile.TemporaryDirectory() as td:
            vid = os.path.join(td, "in.mp4")
            srt_file = os.path.join(td, "caps.srt")
            out = os.path.join(td, "out.mp4")
            open(vid, "wb").write(b"\x00")
            open(srt_file, "w", encoding="utf-8").write(existing)

            captured = {}

            def _fake_run(cmd, **kwargs):
                captured["cmd"] = cmd

                class _Res:
                    returncode = 0
                    stderr = ""

                return _Res()

            with (
                patch("modules.video_maker.is_ffmpeg_available", return_value=True),
                patch("modules.video_maker.subprocess.run", side_effect=_fake_run),
            ):
                ok, res = burn_subtitles_ffmpeg(vid, srt_file, out, font_size=22)

            self.assertTrue(ok)
            self.assertEqual(res, out)
            vf_arg = captured["cmd"][captured["cmd"].index("-vf") + 1]
            self.assertIn(f"subtitles='{_escape_ffmpeg_filter_path(srt_file)}'", vf_arg)
            self.assertIn("FontSize=22", vf_arg)

    def test_render_lipsync_native_multisegment_concat_and_mux(self):
        client = ComfyClient(base_url="http://127.0.0.1:8188")
        with tempfile.TemporaryDirectory() as td:
            img = os.path.join(td, "p.png")
            aud = os.path.join(td, "a.wav")
            out = os.path.join(td, "final.mp4")
            with open(img, "wb") as f:
                f.write(b"\x89PNG\r\n\x1a\n")
            with open(aud, "wb") as f:
                f.write(b"RIFF")

            queued_workflows = []
            ffmpeg_cmds = []
            concat_calls = []

            def _fake_subproc(cmd, **kwargs):
                ffmpeg_cmds.append(cmd)
                # Touch expected output path (last arg) so downstream steps see it
                target = cmd[-1]
                if isinstance(target, str) and (target.endswith(".wav") or target.endswith(".mp4")):
                    with open(target, "wb") as f:
                        f.write(b"MOCK")

                class _Res:
                    returncode = 0
                    stderr = b""

                return _Res()

            def _fake_save(outputs, run_start, dest_path):
                with open(dest_path, "wb") as f:
                    f.write(b"RAW_SEG")
                return True, dest_path

            def _fake_extract(video_path, out_img):
                with open(out_img, "wb") as f:
                    f.write(b"\x89PNG\r\n\x1a\n")
                return True, out_img

            def _fake_concat(segs, out_path, **kwargs):
                concat_calls.append(list(segs))
                with open(out_path, "wb") as f:
                    f.write(b"STITCHED")
                return True, out_path

            def _fake_queue(wf):
                queued_workflows.append(wf)
                return f"pid_{len(queued_workflows)}"

            with (
                patch.object(client, "is_alive", return_value=True),
                patch.object(client, "check_minimax_render_prerequisites", return_value=(True, "", {})),
                patch.object(client, "check_node_exists", return_value=True),
                patch.object(client, "upload_image", side_effect=lambda p: os.path.basename(p)),
                patch.object(client, "upload_audio", side_effect=lambda p: os.path.basename(p)),
                patch.object(client, "resolve_minimax_models", return_value=self._resolved()),
                patch.object(client, "queue_prompt", side_effect=_fake_queue),
                patch.object(client, "wait_for_completion", return_value=[{"filename": "s.mp4"}]),
                patch.object(client, "_save_comfy_video_output", side_effect=_fake_save),
                patch("modules.video_comfy.subprocess.run", side_effect=_fake_subproc),
                patch("modules.video_stitcher.is_ffmpeg_available", return_value=True),
                patch("modules.video_stitcher.extract_last_frame", side_effect=_fake_extract),
                patch("modules.video_stitcher.concat_segments", side_effect=_fake_concat),
            ):
                ok, res = client.render_lipsync_ai(
                    portrait_image_path=img,
                    audio_path=aud,
                    prompt="Talking head studio shot",
                    cut_instruction="",
                    start_time=2.0,
                    duration=12.0,
                    resolution="480p",
                    fps=24,
                    seed=100,
                    visual_strength=0.99,
                    use_demucs=False,
                    use_captions=False,
                    captions_text="",
                    dest_path=out,
                    turbo=True,
                    lipsync_backend="native",
                    max_segment_sec=10.0,
                )

            self.assertTrue(ok, res)
            self.assertEqual(res, out)
            self.assertTrue(os.path.isfile(out))
            # 12s with max 10s -> 2 balanced segments (seeds 100 and 101)
            self.assertEqual(len(queued_workflows), 2)
            self.assertEqual(queued_workflows[0]["9"]["inputs"]["seed"], 100)
            self.assertEqual(queued_workflows[1]["9"]["inputs"]["seed"], 101)
            # Second segment should carry last frame as ref_image_0 and original portrait as ref_image_1
            self.assertEqual(queued_workflows[1]["5"]["inputs"]["image"], "seg_000_last.png")
            self.assertEqual(queued_workflows[1]["6"]["inputs"]["image"], "p.png")
            # Both normalized segments concatenated before final audio mux
            self.assertEqual(len(concat_calls), 1)
            self.assertEqual(len(concat_calls[0]), 2)
            # Verify final mux command maps video 0 and audio 1 with -shortest
            mux_cmd = ffmpeg_cmds[-1]
            self.assertIn("-map", mux_cmd)
            self.assertIn("0:v:0", mux_cmd)
            self.assertIn("1:a:0", mux_cmd)
            self.assertIn("-shortest", mux_cmd)


if __name__ == "__main__":
    unittest.main()
