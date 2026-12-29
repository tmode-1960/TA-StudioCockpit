"""Static hygiene checks for server.py, modules/, and release metadata."""

import glob
import os
import re
import unittest


REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestServerAndReleaseHygiene(unittest.TestCase):
    def test_no_send_json_status_code_typo(self):
        """handler.send_json uses status=, never status_code=."""
        py_files = [os.path.join(REPO_ROOT, "server.py")]
        py_files.extend(sorted(glob.glob(os.path.join(REPO_ROOT, "modules", "*.py"))))

        offenders = []
        pattern = re.compile(r"send_json\([^)]*\bstatus_code\s*=", re.DOTALL)
        for path in py_files:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                text = f.read()
            if pattern.search(text):
                offenders.append(os.path.relpath(path, REPO_ROOT))

        self.assertEqual(offenders, [], f"Found send_json(..., status_code=...) in: {offenders}")

    def test_version_file_matches_changelog_and_readmes(self):
        version_path = os.path.join(REPO_ROOT, "version.txt")
        with open(version_path, "r", encoding="utf-8") as f:
            ver = f.read().strip()
        self.assertRegex(ver, r"^\d+\.\d+$", f"Unexpected version format: {ver!r}")

        for rel in ("CHANGELOG.md", "README.md", "README.de.md"):
            path = os.path.join(REPO_ROOT, rel)
            if not os.path.exists(path):
                continue
            with open(path, "r", encoding="utf-8") as f:
                text = f.read()
            with self.subTest(doc=rel):
                self.assertIn(
                    f"v{ver}",
                    text,
                    f"{rel} does not mention current version v{ver}",
                )

    def test_critical_server_endpoints_present(self):
        server_path = os.path.join(REPO_ROOT, "server.py")
        updater_path = os.path.join(REPO_ROOT, "modules", "updater.py")
        with open(server_path, "r", encoding="utf-8") as f:
            combined = f.read()
        if os.path.exists(updater_path):
            with open(updater_path, "r", encoding="utf-8") as f:
                combined += "\n" + f.read()
        for snippet in ("/output/", "/api/history", "/api/update/install"):
            with self.subTest(endpoint=snippet):
                self.assertIn(snippet, combined, f"Missing expected endpoint: {snippet}")


if __name__ == "__main__":
    unittest.main()
