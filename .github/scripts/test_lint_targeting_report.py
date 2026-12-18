"""Tests for lint_targeting_report.py.

Intent (captain): lint targeting on every build, show a result for every guide,
and keep real lint failures failing without hiding the other results.
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "lint_targeting_report.py"

GOOD = {"targeting": {"match": {"urlPrefix": "/dashboards"}}}
# urlPrefix "/" matches every page; lint-targeting.py reports it.
BROAD = {"targeting": {"match": {"urlPrefix": "/"}}}
UNTARGETED = {"id": "no-targeting", "type": "guide"}


def run(files, *extra):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, content in files.items():
            (root / name).mkdir()
            text = content if isinstance(content, str) else json.dumps(content)
            (root / name / "manifest.json").write_text(text)
        result = subprocess.run(
            [sys.executable, str(SCRIPT), *extra],
            cwd=root, capture_output=True, text=True,
        )
        return result


class ReportTest(unittest.TestCase):
    def test_clean_repo_passes_and_distinguishes_skipped(self):
        result = run({"a-guide": GOOD, "b-guide": GOOD, "c-guide": UNTARGETED})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("- Linted: 2 packages", result.stdout)
        self.assertIn("- Passed: 2", result.stdout)
        self.assertIn("- Failed: 0 (0 finding(s))", result.stdout)
        self.assertIn("- Skipped: 1 manifests", result.stdout)
        self.assertIn("- `c-guide`", result.stdout)

    def test_finding_fails_with_annotation_and_keeps_other_results(self):
        result = run({"a-guide": GOOD, "broad-guide": BROAD, "z-guide": GOOD})
        self.assertEqual(result.returncode, 1)
        self.assertIn(
            '::error file=broad-guide/manifest.json::match: urlPrefix "/" matches every page',
            result.stdout,
        )
        self.assertIn("- Passed: 2", result.stdout)
        self.assertIn("- Failed: 1 (1 finding(s))", result.stdout)
        # Packages after the failing one are still reported.
        self.assertIn("- `z-guide`", result.stdout)

    def test_invalid_json_fails_instead_of_being_skipped(self):
        result = run({"a-guide": GOOD, "broken": "{not json"})
        self.assertEqual(result.returncode, 1)
        self.assertIn("::error file=broken/manifest.json::invalid JSON", result.stdout)

    def test_no_targeted_manifests_is_an_error(self):
        result = run({"c-guide": UNTARGETED})
        self.assertEqual(result.returncode, 2)

    def test_summary_file_receives_the_table(self):
        with tempfile.NamedTemporaryFile("r", suffix=".md") as summary:
            result = run({"a-guide": GOOD}, "--summary", summary.name)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("## Targeting lint", summary.read())

    def test_node_modules_manifests_are_ignored(self):
        result = run({"a-guide": GOOD, "node_modules": BROAD})
        self.assertEqual(result.returncode, 0, result.stdout)


if __name__ == "__main__":
    unittest.main()
