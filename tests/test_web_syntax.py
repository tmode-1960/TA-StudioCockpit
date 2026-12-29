"""Validate JavaScript syntax for all files in web/ using `node --check`."""

import glob
import os
import shutil
import subprocess
import unittest


REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB_DIR = os.path.join(REPO_ROOT, "web")


class TestWebJsSyntax(unittest.TestCase):
    def test_all_web_js_files_pass_node_check(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed in PATH")

        js_files = sorted(glob.glob(os.path.join(WEB_DIR, "*.js")))
        self.assertGreater(len(js_files), 0, "No JS files found in web/")

        failures = []
        for path in js_files:
            proc = subprocess.run(
                [node, "--check", path],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            if proc.returncode != 0:
                rel = os.path.relpath(path, REPO_ROOT)
                failures.append(f"{rel}: {proc.stderr.strip() or proc.stdout.strip()}")

        self.assertEqual(failures, [], "JS syntax errors found:\n" + "\n".join(failures))


if __name__ == "__main__":
    unittest.main()
