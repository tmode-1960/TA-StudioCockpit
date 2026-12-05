import json
import unittest
from unittest.mock import patch

from modules import video_maker


class StoryboardLineSplitTests(unittest.TestCase):
    def test_multiline_template_creates_one_scene_per_line(self):
        idea = "Szene eins im Wald\n\nSzene zwei am See\nSzene drei bei Nacht"
        scenes = video_maker._generate_storyboard_template(idea, shot_count=5, vibe="cinematic")
        self.assertEqual(len(scenes), 3)
        self.assertIn("Szene eins im Wald", scenes[0]["prompt"])
        self.assertNotIn("Szene zwei", scenes[0]["prompt"])
        self.assertIn("Szene zwei am See", scenes[1]["prompt"])
        self.assertNotIn("Szene eins", scenes[1]["prompt"])
        self.assertIn("Szene drei bei Nacht", scenes[2]["prompt"])

    def test_singleline_template_uses_shot_count(self):
        scenes = video_maker._generate_storyboard_template("Ein Held reitet los", shot_count=4, vibe="cinematic")
        self.assertEqual(len(scenes), 4)
        for sc in scenes:
            self.assertIn("Ein Held reitet los", sc["prompt"])

    def test_llm_prompt_mentions_one_scene_per_line_for_multiline(self):
        prompt = video_maker._build_storyboard_llm_prompt("Erste Zeile\nZweite Zeile", shot_count=5, vibe="anime")
        self.assertIn("1. Erste Zeile", prompt)
        self.assertIn("2. Zweite Zeile", prompt)
        self.assertIn("exactly 2", prompt)

    def test_normalize_uses_per_line_fallback_when_prompt_missing(self):
        raw = [{"id": 1}, {"id": 2}]
        scenes = video_maker._normalize_storyboard_scenes(raw, "Alpha\nBeta", "cinematic")
        self.assertEqual(scenes[0]["prompt"], "Alpha")
        self.assertEqual(scenes[1]["prompt"], "Beta")

    def test_director_supports_lmstudio_provider_prefix(self):
        fake_scenes = [{"id": 1, "title": "S1", "prompt": "Test", "duration": 4.0, "camera": "Pan", "from_prev": False}]
        with patch.object(video_maker, "query_lmstudio_storyboard", return_value=(fake_scenes, "qwen3-8b")) as mock_lms:
            scenes, provider = video_maker.generate_ai_storyboard_director(
                "Eine Idee", 3, "cinematic",
                cfg={"llm_provider": "LMStudio/qwen3-8b", "lmstudio_url": "http://127.0.0.1:1234"},
            )
        mock_lms.assert_called_once()
        self.assertEqual(provider, "LM Studio (qwen3-8b)")
        self.assertEqual(len(scenes), 1)


if __name__ == "__main__":
    unittest.main()
