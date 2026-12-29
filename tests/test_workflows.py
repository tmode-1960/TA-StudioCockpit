"""Validate all JSON workflow files under workflows/."""

import glob
import json
import os
import unittest


REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKFLOWS_DIR = os.path.join(REPO_ROOT, "workflows")


class TestWorkflows(unittest.TestCase):
    def test_all_workflow_json_files_are_valid(self):
        files = sorted(
            glob.glob(os.path.join(WORKFLOWS_DIR, "**", "*.json"), recursive=True)
        )
        self.assertGreater(len(files), 0, "No workflow JSON files found")

        for path in files:
            rel = os.path.relpath(path, REPO_ROOT)
            with self.subTest(workflow=rel):
                with open(path, "r", encoding="utf-8") as f:
                    raw = f.read()
                if "{{" in raw:
                    # Template workflow with unquoted placeholders like {{width}}
                    continue
                data = json.loads(raw)
                self.assertIsInstance(data, (dict, list), f"{rel} must be a JSON object or array")

    def test_api_format_workflows_have_no_dangling_links(self):
        files = sorted(
            glob.glob(os.path.join(WORKFLOWS_DIR, "**", "*.json"), recursive=True)
        )
        for path in files:
            with open(path, "r", encoding="utf-8") as f:
                raw = f.read()
            if "{{" in raw:
                continue
            data = json.loads(raw)
            if not isinstance(data, dict):
                continue
            # Detect ComfyUI API prompt format: dict of node_id -> {"class_type": ..., "inputs": ...}
            if not data or not all(
                isinstance(v, dict) and "class_type" in v for v in data.values()
            ):
                continue

            rel = os.path.relpath(path, REPO_ROOT)
            valid_ids = set(data.keys())
            with self.subTest(workflow=rel):
                for nid, node in data.items():
                    inputs = node.get("inputs", {})
                    if not isinstance(inputs, dict):
                        continue
                    for key, val in inputs.items():
                        if isinstance(val, list) and len(val) == 2 and isinstance(val[0], str):
                            self.assertIn(
                                val[0],
                                valid_ids,
                                f"{rel}: node {nid}.{key} references missing node '{val[0]}'",
                            )


if __name__ == "__main__":
    unittest.main()
