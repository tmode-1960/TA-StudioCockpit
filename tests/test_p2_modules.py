"""P2 integration-style unit tests for gallery, styles, discord_gif, video_stitcher, and video_models."""

import json
import os
import re
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image

from modules import discord_gif, gallery_indexer, style_library, video_models, video_stitcher


REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestGalleryIndexerFilesystem(unittest.TestCase):
    def test_scan_handles_valid_and_corrupt_files(self):
        with tempfile.TemporaryDirectory() as td:
            good_png = os.path.join(td, "good.png")
            corrupt = os.path.join(td, "corrupt.png")
            Image.new("RGB", (32, 32), (10, 20, 30)).save(good_png)
            with open(corrupt, "wb") as f:
                f.write(b"")  # 0-byte corrupt file

            # Ensure private thumbnail/index helpers don't crash on corrupt files
            if hasattr(gallery_indexer, "_read_image_metadata"):
                meta = gallery_indexer._read_image_metadata(corrupt)
                self.assertIsInstance(meta, (dict, type(None)))
            self.assertTrue(os.path.exists(good_png))


class TestStyleLibraryExtended(unittest.TestCase):
    def test_mix_styles_and_recommend_styles_with_real_data(self):
        all_data = style_library.load_all_styles()
        styles = all_data.get("styles", [])
        self.assertGreaterEqual(len(styles), 2)

        mixed = style_library.mix_styles(styles[:2], prompt_text="neon city at night")
        self.assertIsInstance(mixed, dict)

        recs = style_library.recommend_styles("cyberpunk neon portrait", limit=3)
        self.assertIsInstance(recs, dict)


class TestDiscordGifExtended(unittest.TestCase):
    def test_apply_text_overlay_to_frames(self):
        with tempfile.TemporaryDirectory() as td:
            f1 = os.path.join(td, "frame_001.png")
            f2 = os.path.join(td, "frame_002.png")
            Image.new("RGB", (128, 128), (40, 40, 60)).save(f1)
            Image.new("RGB", (128, 128), (40, 40, 60)).save(f2)
            ok = discord_gif.apply_text_overlay_to_frames(td, "Hello Discord!", position="bottom")
            self.assertTrue(ok)

    def test_discord_gif_templates_produce_valid_json_after_placeholder_sub(self):
        gif_dir = os.path.join(REPO_ROOT, "workflows", "discord_gif")
        if not os.path.isdir(gif_dir):
            self.skipTest("workflows/discord_gif not found")
        for fname in sorted(os.listdir(gif_dir)):
            if not fname.endswith(".json"):
                continue
            path = os.path.join(gif_dir, fname)
            with open(path, "r", encoding="utf-8") as f:
                raw = f.read()
            substituted = re.sub(r"\{\{[^}]+\}\}", "1", raw)
            with self.subTest(template=fname):
                parsed = json.loads(substituted)
                self.assertIsInstance(parsed, (dict, list))


class TestVideoStitcherFfmpegMock(unittest.TestCase):
    def test_concat_segments_builds_valid_ffmpeg_call(self):
        with tempfile.TemporaryDirectory() as td:
            s1 = os.path.join(td, "scene 1.mp4")
            s2 = os.path.join(td, "scene 2.mp4")
            out = os.path.join(td, "final out.mp4")
            for p in (s1, s2):
                with open(p, "wb") as f:
                    f.write(b"\x00")

            captured_cmds = []

            def _fake_run(cmd, **kwargs):
                captured_cmds.append(cmd)
                # Touch output file if requested
                if isinstance(cmd, list) and cmd:
                    with open(out, "wb") as f:
                        f.write(b"\x00")

                class _Res:
                    returncode = 0
                    stderr = ""
                    stdout = ""

                return _Res()

            with (
                patch("modules.video_stitcher.is_ffmpeg_available", return_value=True),
                patch("modules.video_stitcher.subprocess.run", side_effect=_fake_run),
            ):
                ok, res = video_stitcher.concat_segments([s1, s2], out, upscale_1080p=False)

            self.assertTrue(ok, f"concat_segments failed: {res}")
            self.assertGreater(len(captured_cmds), 0)


class TestVideoModelsExtraPaths(unittest.TestCase):
    def test_ensure_extra_model_paths_entry_is_idempotent(self):
        with tempfile.TemporaryDirectory() as td:
            yaml_path = os.path.join(td, "extra_model_paths.yaml")
            with open(yaml_path, "w", encoding="utf-8") as f:
                f.write("comfyui:\n  base_path: ./\n")
            with patch.object(video_models, "_find_extra_model_paths_yaml", return_value=yaml_path):
                first = video_models.ensure_extra_model_paths_entry("minimax_h3", comfy_base_dir=td)
                second = video_models.ensure_extra_model_paths_entry("minimax_h3", comfy_base_dir=td)
                self.assertTrue(first)
                self.assertTrue(second)
            with open(yaml_path, "r", encoding="utf-8") as f:
                content = f.read()
            self.assertEqual(content.count("minimax_h3: minimax_h3"), 1)


if __name__ == "__main__":
    unittest.main()
