import unittest
from modules.video_comfy import filter_refpacks_for_prompt


class TestRefPackPromptFilter(unittest.TestCase):
    def setUp(self):
        self.refpacks = [
            {"filename": "viking_axe.safetensors", "role": "item"},
            {"filename": "viking_shield.safetensors", "role": "item"},
            {"filename": "brunhilda_look_v2.safetensors", "role": "character"},
        ]

    def test_no_tags_returns_empty(self):
        prompt = (
            "Cinematic slow-motion wide shot of a dark Nordic pine forest "
            "glowing warmly with orange firelight and rising amber embers."
        )
        self.assertEqual(filter_refpacks_for_prompt(self.refpacks, prompt), [])

    def test_all_three_tags_case_insensitive(self):
        prompt = "Close-up of <Character 1> holding her <item 1> and <ITEM 2>."
        out = filter_refpacks_for_prompt(self.refpacks, prompt)
        self.assertEqual(
            [r["filename"] for r in out],
            [
                "viking_axe.safetensors",
                "viking_shield.safetensors",
                "brunhilda_look_v2.safetensors",
            ],
        )

    def test_only_character_excludes_items(self):
        prompt = "Medium close-up of <Character 1> standing calmly by the shore."
        out = filter_refpacks_for_prompt(self.refpacks, prompt)
        self.assertEqual([r["filename"] for r in out], ["brunhilda_look_v2.safetensors"])

    def test_subject_alias_matches_character(self):
        prompt = "Portrait of <Subject 1> facing the wind."
        out = filter_refpacks_for_prompt(self.refpacks, prompt)
        self.assertEqual([r["filename"] for r in out], ["brunhilda_look_v2.safetensors"])

    def test_only_second_item_matches_index_2(self):
        prompt = "Detail shot of <item 2> resting on wet black pebbles."
        out = filter_refpacks_for_prompt(self.refpacks, prompt)
        self.assertEqual([r["filename"] for r in out], ["viking_shield.safetensors"])


if __name__ == "__main__":
    unittest.main()
