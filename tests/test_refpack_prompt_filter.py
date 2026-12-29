import unittest
from modules.video_comfy import filter_refpacks_for_prompt, filter_and_renumber_refpacks_for_prompt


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

    def test_only_second_item_renumbers_to_index_1(self):
        prompt = "Detail shot of <item 2> resting on wet black pebbles."
        out, rewritten = filter_and_renumber_refpacks_for_prompt(self.refpacks, prompt)
        self.assertEqual([r["filename"] for r in out], ["viking_shield.safetensors"])
        self.assertIn("<item 1>", rewritten)
        self.assertNotIn("<item 2>", rewritten)

    def test_only_second_character_renumbers_to_1_and_excludes_first(self):
        rps = [
            {"filename": "runa_not_war.safetensors", "role": "character"},
            {"filename": "brunhilda_look_v2.safetensors", "role": "character"},
        ]
        prompt = "Close-up of <Character 2> facing the storm."
        out, rewritten = filter_and_renumber_refpacks_for_prompt(rps, prompt)
        self.assertEqual([r["filename"] for r in out], ["brunhilda_look_v2.safetensors"])
        self.assertIn("<Character 1>", rewritten)
        self.assertNotIn("<Character 2>", rewritten)

    def test_both_characters_keep_original_indices(self):
        rps = [
            {"filename": "man.safetensors", "role": "character"},
            {"filename": "woman.safetensors", "role": "character"},
        ]
        prompt = "Wide shot of <Character 1> talking to <Character 2>."
        out, rewritten = filter_and_renumber_refpacks_for_prompt(rps, prompt)
        self.assertEqual([r["filename"] for r in out], ["man.safetensors", "woman.safetensors"])
        self.assertEqual(rewritten, prompt)


if __name__ == "__main__":
    unittest.main()
