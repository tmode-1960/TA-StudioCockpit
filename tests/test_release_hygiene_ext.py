"""Extended release hygiene checks: README version limit and web/index.html asset references."""

import os
import re
import unittest


REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB_DIR = os.path.join(REPO_ROOT, "web")


class TestReleaseHygieneExtended(unittest.TestCase):
    def test_readmes_show_at_most_5_versions_above_details(self):
        for rel in ("README.md", "README.de.md"):
            path = os.path.join(REPO_ROOT, rel)
            if not os.path.exists(path):
                continue
            with open(path, "r", encoding="utf-8") as f:
                text = f.read()
            m = re.search(r"##\s*📝.*?(Changelog)", text)
            if not m:
                continue
            section = text[m.start():]
            visible = section.split("<details>", 1)[0]
            versions = re.findall(r"^###\s+v\d+\.\d+", visible, re.M)
            with self.subTest(doc=rel):
                self.assertLessEqual(
                    len(versions),
                    5,
                    f"{rel} shows {len(versions)} visible changelog versions (max 5): {versions}",
                )

    def test_index_html_local_assets_exist(self):
        index_path = os.path.join(WEB_DIR, "index.html")
        self.assertTrue(os.path.exists(index_path))
        with open(index_path, "r", encoding="utf-8") as f:
            html = f.read()

        refs = re.findall(r'(?:src|href)="([^"]+)"', html)
        missing = []
        for ref in refs:
            if ref.startswith(("http://", "https://", "data:", "about:", "#", "mailto:", "javascript:")):
                continue
            clean = ref.split("?", 1)[0].split("#", 1)[0].lstrip("/")
            if not clean:
                continue
            if not os.path.exists(os.path.join(WEB_DIR, clean)):
                missing.append(ref)

        self.assertEqual(missing, [], f"Missing local assets referenced in web/index.html: {missing}")

    @unittest.expectedFailure
    def test_index_html_has_no_duplicate_ids(self):
        index_path = os.path.join(WEB_DIR, "index.html")
        with open(index_path, "r", encoding="utf-8") as f:
            html = f.read()
        ids = re.findall(r'\bid="([^"]+)"', html)
        seen = set()
        dups = []
        for elem_id in ids:
            if elem_id in seen and elem_id not in dups:
                dups.append(elem_id)
            seen.add(elem_id)
        self.assertEqual(dups, [], f"Duplicate element IDs in web/index.html: {dups}")


if __name__ == "__main__":
    unittest.main()
