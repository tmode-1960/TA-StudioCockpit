"""Focused unit tests for core helper modules without external dependencies."""

import os
import tempfile
import unittest
from PIL import Image

from modules import (
    discord_gif,
    gallery_indexer,
    image_edit_presets,
    prompt_library,
    style_library,
    video_models,
    video_stitcher,
)


class TestPromptLibrary(unittest.TestCase):
    def test_load_all_prompts_returns_dict_with_prompts(self):
        data = prompt_library.load_all_prompts()
        self.assertIsInstance(data, dict)
        self.assertIn("prompts", data)
        self.assertIsInstance(data["prompts"], list)

    def test_generate_wildcard_prompt_returns_dict(self):
        res = prompt_library.generate_wildcard_prompt()
        self.assertIsInstance(res, dict)
        self.assertIn("positive", res)
        self.assertIsInstance(res["positive"], str)
        self.assertTrue(len(res["positive"].strip()) > 0)


class TestStyleLibrary(unittest.TestCase):
    def test_load_all_styles_returns_dict_with_styles(self):
        data = style_library.load_all_styles()
        self.assertIsInstance(data, dict)
        self.assertIn("styles", data)
        self.assertIsInstance(data["styles"], list)
        self.assertGreater(len(data["styles"]), 0)

    def test_mix_styles_handles_empty_input(self):
        res = style_library.mix_styles([])
        self.assertIsInstance(res, (dict, str))


class TestImageEditPresets(unittest.TestCase):
    def test_load_all_presets_returns_dict_with_presets(self):
        data = image_edit_presets.load_all_presets()
        self.assertIsInstance(data, dict)
        self.assertIn("presets", data)
        self.assertIsInstance(data["presets"], list)


class TestGalleryIndexer(unittest.TestCase):
    def test_get_all_roots_returns_list(self):
        roots = gallery_indexer.get_all_roots()
        self.assertIsInstance(roots, list)


class TestDiscordGif(unittest.TestCase):
    def test_get_workflows_list_returns_list(self):
        wfs = discord_gif.get_workflows_list()
        self.assertIsInstance(wfs, list)

    def test_compile_frames_to_gif_pillow_creates_gif(self):
        with tempfile.TemporaryDirectory() as td:
            f1 = os.path.join(td, "frame_001.png")
            f2 = os.path.join(td, "frame_002.png")
            out = os.path.join(td, "out.gif")
            Image.new("RGB", (16, 16), (255, 0, 0)).save(f1)
            Image.new("RGB", (16, 16), (0, 0, 255)).save(f2)
            ok = discord_gif.compile_frames_to_gif_pillow(td, out, fps=5)
            self.assertTrue(ok)
            self.assertTrue(os.path.exists(out))
            self.assertGreater(os.path.getsize(out), 0)

    def test_scan_custom_directory_finds_images_and_ignores_missing(self):
        self.assertEqual(discord_gif.scan_custom_directory("Z:\\definitely_missing_dir_xyz"), [])
        with tempfile.TemporaryDirectory() as td:
            img_path = os.path.join(td, "sample.gif")
            Image.new("RGB", (8, 8), (0, 255, 0)).save(img_path)
            found = discord_gif.scan_custom_directory(td)
            self.assertIsInstance(found, list)
            self.assertEqual(len(found), 1)


class TestVideoModels(unittest.TestCase):
    def test_get_disk_free_gb_positive(self):
        free = video_models.get_disk_free_gb(os.getcwd())
        self.assertIsInstance(free, (int, float))
        self.assertGreater(free, 0)


class TestVideoStitcher(unittest.TestCase):
    def test_normalize_upscale_target(self):
        self.assertIsInstance(video_stitcher.normalize_upscale_target("1080p"), str)
        self.assertIsInstance(video_stitcher.normalize_upscale_target("none"), str)

    def test_get_upscale_dimensions_1080p(self):
        dims = video_stitcher.get_upscale_dimensions("1080p")
        self.assertIsInstance(dims, tuple)
        self.assertEqual(len(dims), 2)
        self.assertTrue(all(isinstance(d, int) and d > 0 for d in dims))


if __name__ == "__main__":
    unittest.main()
