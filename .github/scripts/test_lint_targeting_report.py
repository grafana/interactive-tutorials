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
        self.assertIn("::error file=broken/manifest.json::invalid manifest: invalid JSON", result.stdout)

    def test_no_targeted_manifests_is_an_error(self):
        result = run({"c-guide": UNTARGETED})
        self.assertEqual(result.returncode, 2)

    def test_summary_file_on_failing_run_names_every_result(self):
        with tempfile.NamedTemporaryFile("r", suffix=".md") as summary:
            result = run(
                {"a-guide": GOOD, "broad-guide": BROAD, "c-guide": UNTARGETED},
                "--summary", summary.name,
            )
            text = summary.read()
        self.assertEqual(result.returncode, 1)
        self.assertIn("- Passed: 1", text)
        self.assertIn("- Failed: 1 (1 finding(s))", text)
        self.assertIn("| `broad-guide` | match: urlPrefix", text)
        self.assertIn("- `a-guide`", text)
        self.assertIn("- `c-guide`", text)

    def test_malformed_manifests_fail_individually_and_others_stay_visible(self):
        result = run({
            "a-guide": GOOD,
            "list-root": "[1, 2]",
            "bad-targeting": {"targeting": "nope"},
            "bad-and": {"targeting": {"match": {"and": 5}}},
            "z-guide": GOOD,
        })
        self.assertEqual(result.returncode, 1)
        for name in ("list-root", "bad-targeting", "bad-and"):
            self.assertIn(f"::error file={name}/manifest.json::invalid manifest", result.stdout)
        self.assertIn("- Passed: 2", result.stdout)
        self.assertIn("- `z-guide`", result.stdout)

    def test_all_skipped_tree_still_publishes_inventory_before_failing(self):
        with tempfile.NamedTemporaryFile("r", suffix=".md") as summary:
            result = run({"c-guide": UNTARGETED}, "--summary", summary.name)
            text = summary.read()
        self.assertEqual(result.returncode, 2)
        self.assertIn("- `c-guide`", text)

    def test_guide_without_manifest_is_listed_but_does_not_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a-guide").mkdir()
            (root / "a-guide" / "manifest.json").write_text(json.dumps(GOOD))
            (root / "no-manifest").mkdir()
            (root / "no-manifest" / "content.json").write_text("{}")
            # shared/ is outside the guide scope of the missing-manifest check.
            (root / "shared" / "snippets" / "s").mkdir(parents=True)
            (root / "shared" / "snippets" / "s" / "content.json").write_text("{}")
            out = subprocess.run([sys.executable, str(SCRIPT)], cwd=root,
                                 capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("- No manifest: 1 guides", out.stdout)
        self.assertIn("- `no-manifest`", out.stdout)
        self.assertNotIn("snippets", out.stdout)

    def test_match_nested_past_the_recursion_limit_fails_only_that_guide(self):
        deep = "{\"urlPrefix\": \"/x\"}"
        for _ in range(2000):
            deep = "{\"and\": [" + deep + "]}"
        result = run({"a-guide": GOOD, "deep": '{"targeting": {"match": ' + deep + '}}'})
        self.assertEqual(result.returncode, 1)
        self.assertIn("::error file=deep/manifest.json::invalid manifest", result.stdout)
        self.assertIn("- Passed: 1", result.stdout)

    def test_node_modules_manifests_are_ignored(self):
        result = run({"a-guide": GOOD, "node_modules": BROAD})
        self.assertEqual(result.returncode, 0, result.stdout)



LINT = Path(__file__).resolve().parents[2] / "scripts" / "lint-targeting.py"


class StandaloneLintTest(unittest.TestCase):
    """The standalone lint keeps stopping on a manifest it cannot read as an object."""

    def standalone(self, files, *extra):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, content in files.items():
                (root / name).mkdir()
                (root / name / "manifest.json").write_text(content)
            return subprocess.run([sys.executable, str(LINT), *extra], cwd=root,
                                  capture_output=True, text=True)

    def test_non_object_manifest_stops_the_lint(self):
        good = json.dumps(GOOD)
        for extra in ((), ("--report",)):
            result = self.standalone({"a": good, "b": "[1]"}, *extra)
            self.assertNotEqual(result.returncode, 0, extra)

    def test_falsey_targeting_is_still_skipped_not_fatal(self):
        files = {"a": json.dumps(GOOD)}
        for i, value in enumerate(("[]", "false", "0", '""', "null")):
            files[f"f{i}"] = '{"targeting": ' + value + "}"
        for extra in ((), ("--report",)):
            result = self.standalone(files, *extra)
            self.assertEqual(result.returncode, 0, (extra, result.stderr))

    def test_malformed_json_is_still_skipped_with_a_message(self):
        result = self.standalone({"a": json.dumps(GOOD), "b": "{x"})
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("b/manifest.json", result.stderr)


if __name__ == "__main__":
    unittest.main()
