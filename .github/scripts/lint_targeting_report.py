#!/usr/bin/env python3
"""Run scripts/lint-targeting.py over every manifest and report each result.

The lint script prints only its findings. CI needs a result for every guide, so
this wrapper reuses the script's own `inventory` (the one manifest scan) and `lint` and
adds a per-package table (passed, failed, skipped), GitHub error annotations,
and a Markdown summary. It exits 1 when any package has a finding, so a build
fails on new targeting regressions while still showing every other result.

Run from the repository root:

    python3 .github/scripts/lint_targeting_report.py [--summary FILE]
"""

import importlib.util
import sys
from pathlib import Path

# Same scope as the "guides missing manifest.json" step in validate-json.yml.
GUIDE_EXCLUDED = {"node_modules", "shared", "pathfinder-app", ".git"}
LINT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "lint-targeting.py"


def load_lint_module():
    # The script's hyphenated name is not importable with a plain import.
    spec = importlib.util.spec_from_file_location("lint_targeting", LINT_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def escape_annotation(text):
    # GitHub workflow commands treat these characters as delimiters.
    return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def collect(root, lint_module):
    """Return (results, skipped, invalid, unmanifested) for every guide under root.

    results maps package -> list of finding strings (empty list means passed).
    unmanifested lists guide directories holding content.json but no manifest.json;
    the existing missing-manifest check owns failing on those.
    """
    targeted, skipped, invalid = lint_module.inventory(root)
    results = {}
    for package, match in targeted.items():
        try:
            results[package] = [f for _, f in lint_module.lint(package, match)]
        except (TypeError, AttributeError, RecursionError) as exc:
            # A malformed match (e.g. `and` that is not a list) must not hide other guides.
            invalid.append((package, f"cannot lint match: {exc}"))
    unmanifested = sorted(
        str(path.parent.relative_to(root))
        for path in root.glob("**/content.json")
        if not set(path.relative_to(root).parts) & GUIDE_EXCLUDED
        and not (path.parent / "manifest.json").exists()
    )
    return results, skipped, sorted(invalid), unmanifested


def render_summary(results, skipped, invalid, unmanifested=()):
    failed = {p: f for p, f in results.items() if f}
    passed = [p for p, f in results.items() if not f]
    total_findings = sum(len(f) for f in failed.values()) + len(invalid)
    lines = [
        "## Targeting lint",
        "",
        f"- Linted: {len(results)} packages with `targeting.match`",
        f"- Passed: {len(passed)}",
        f"- Failed: {len(failed) + len(invalid)} ({total_findings} finding(s))",
        f"- Skipped: {len(skipped)} manifests without `targeting.match` (not linted)",
        f"- No manifest: {len(unmanifested)} guides with content.json and no manifest.json (not linted)",
        "",
    ]
    if failed or invalid:
        lines += ["### Failed", "", "| Package | Finding |", "|---|---|"]
        for package, findings in failed.items():
            for finding in findings:
                lines.append(f"| `{package}` | {finding.replace('|', chr(92) + '|')} |")
        for package, error in invalid:
            lines.append(f"| `{package}` | invalid manifest: {error} |")
        lines.append("")
    lines += [
        "<details><summary>Passed packages</summary>",
        "",
        *[f"- `{p}`" for p in passed],
        "",
        "</details>",
        "",
        "<details><summary>Skipped manifests (no targeting)</summary>",
        "",
        *[f"- `{p}`" for p in skipped],
        "",
        "</details>",
        "",
        "<details><summary>Guides without a manifest</summary>",
        "",
        *[f"- `{p}`" for p in unmanifested],
        "",
        "</details>",
        "",
    ]
    return "\n".join(lines)


def main(argv):
    summary_path = None
    if "--summary" in argv:
        summary_path = argv[argv.index("--summary") + 1]

    results, skipped, invalid, unmanifested = collect(Path.cwd(), load_lint_module())

    for package, findings in results.items():
        for finding in findings:
            print(f"::error file={package}/manifest.json::{escape_annotation(finding)}")
    for package, error in invalid:
        print(f"::error file={package}/manifest.json::{escape_annotation('invalid manifest: ' + error)}")

    summary = render_summary(results, skipped, invalid, unmanifested)
    print(summary)
    if summary_path:
        with open(summary_path, "a") as handle:
            handle.write(summary)

    if not results and not invalid:
        print("No manifests with targeting found. Run from the repository root.", file=sys.stderr)
        return 2
    failed = any(results.values()) or invalid
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
