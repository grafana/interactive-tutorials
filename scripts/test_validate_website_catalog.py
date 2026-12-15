"""Exercise the catalog check against small, on-disk guide repositories."""

import contextlib
import io
import json
import os
import runpy
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
catalog_main = runpy.run_path(str(ROOT / "scripts/validate-website-catalog.py"))["main"]
EXAMPLE = yaml.safe_load((ROOT / "get-started-see-explore/website.yaml").read_text())["catalog"]


def section(name):
    return {"type": "section", "id": name, "title": name}


class CatalogTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        schema = Path("docs/schemas/website-catalog-v1.json")
        schema.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / schema, schema)
        self.enterContext(patch.dict(os.environ, {"CATALOG_BASE_SHA": "", "GITHUB_ACTIONS": ""}))

    def guide(self, directory, ids=("one",), *, blocks=None, visibility="public", related=(), match=None, play=False):
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        key = directory.name
        manifest = {"type": "guide", "id": key, "targeting": {"match": match or {}}, "startingLocation": "/explore"}
        (directory / "manifest.json").write_text(json.dumps(manifest))
        content = {"id": key, "title": key, "blocks": [section(i) for i in ids] if blocks is None else blocks}
        (directory / "content.json").write_text(json.dumps(content))
        record = {"schemaVersion": 1, "visibility": visibility}
        if visibility == "public":
            record = dict(EXAMPLE, id=key, title=key)
            record["sections"] = [{"heading": i, "id": i, "outcome": i} for i in ids]
            record["related"] = [{"id": i} for i in related]
            if not play:
                record["launch"] = {"target": "stack"}
        if visibility:
            (directory / "website.yaml").write_text(yaml.safe_dump({"catalog": record}))
        return directory

    def check(self, code):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            result = catalog_main()
        self.assertEqual(result, code, stderr.getvalue())
        return stderr.getvalue()

    def test_branch_order_and_visibility(self):
        branch = {"type": "conditional", "whenTrue": [section("a")], "whenFalse": [
            {"type": "conditional", "whenFalse": [section("b")]}]}
        blocks = [section("first"), branch, section("last")]
        self.guide("listed", ("first", "last"), blocks=blocks)
        self.guide("missing", blocks=[branch], visibility=None)
        self.guide("internal", blocks=[branch], visibility="internal")
        self.guide("empty", blocks=[], visibility=None)
        output = self.check(1)
        self.assertIn("listed/website.yaml", output)
        self.assertIn("missing/website.yaml", output)
        self.guide("missing", blocks=[branch], visibility="internal")
        for ids in [("first", "b", "a", "last"), ("first", "a", "a", "last")]:
            self.guide("listed", ids, blocks=blocks)
            self.assertIn("listed/website.yaml", self.check(1))
        # The duplicate is still invalid when its two preview records have different copy.
        duplicate = self.guide("duplicate", ("a", "a"), blocks=[section("a"), section("a")])
        file = duplicate / "website.yaml"
        data = yaml.safe_load(file.read_text())
        data["catalog"]["sections"][1]["outcome"] = "A different outcome"
        file.write_text(yaml.safe_dump(data))
        self.assertIn("duplicate/website.yaml: catalog section IDs", self.check(1))
        self.guide("duplicate", visibility="internal")
        self.guide("listed", ("first", "a", "b", "last"), blocks=blocks)
        self.assertEqual(self.check(0), "")

    def test_legacy_section_identity(self):
        for guide, position, preview_id, title in [
            ("find-and-investigate-your-first-insight-ml8n", 2, "navigate-to-the-entity-catalog", "Navigate to the entity catalog"),
            ("show-hide-rules-1l2h", 1, "steps", "Steps"),
        ]:
            with self.subTest(guide=guide):
                section_block = {"type": "section", "title": title}
                blocks = [{"type": "markdown"}] * position + [section_block]
                directory = self.guide(guide, (preview_id,), blocks=blocks)
                sidecar = directory / "website.yaml"
                data = yaml.safe_load(sidecar.read_text())
                preview = data["catalog"]["sections"][0]
                preview["heading"] = title
                sidecar.write_text(yaml.safe_dump(data))
                self.assertEqual(self.check(0), "")

                for field in ("heading", "id"):
                    original = preview[field]
                    preview[field] = "wrong"
                    sidecar.write_text(yaml.safe_dump(data))
                    self.assertIn(str(sidecar), self.check(1))
                    preview[field] = original
                sidecar.write_text(yaml.safe_dump(data))

                for changed in (blocks[1:], blocks + [section("extra")],
                                blocks[:-1] + [dict(section_block, id=preview_id)]):
                    (directory / "content.json").write_text(json.dumps({"id": guide, "blocks": changed}))
                    self.assertIn(str(sidecar), self.check(1))
                shutil.rmtree(directory)

        self.guide("new-guide", ("steps",), blocks=[{"type": "markdown"}, {"type": "section", "title": "steps"}])
        self.assertIn("new-guide/website.yaml", self.check(1))

    def test_related_visibility_and_order(self):
        self.guide("folder/alpha", related=["zulu"])
        self.guide("zulu", related=["alpha"])
        self.check(0)
        self.guide("internal", visibility="internal")
        self.guide("empty", blocks=[], visibility=None)
        self.guide("path/descendant")
        self.guide("milestone")
        self.guide("path", visibility=None)
        Path("path/manifest.json").write_text('{"type":"path","milestones":["milestone"]}')
        self.guide("bad")
        Path("bad/content.json").write_text('{"id":"wrong"}')
        invalid = ["internal", "empty", "unknown", "descendant", "milestone", "bad"]
        self.guide("zulu", related=invalid)
        output = self.check(1)
        for key in invalid:
            self.assertIn(repr(key), output)
        self.assertNotIn("folder/alpha/website.yaml", output)

    def test_malformed_files_and_visibility_diagnostics(self):
        for i, document in enumerate(("[unclosed", "[]", "null", "42", "catalog: null", "catalog: {visibility: typo}")):
            directory = self.guide(f"yaml-{i}")
            (directory / "website.yaml").write_text(document)
        for key, name, body in (("broken", "content.json", "{"), ("list", "content.json", "[]"),
                                ("manifest", "manifest.json", "null"), ("child", "content.json", '{"blocks":[42]}')):
            (self.guide(key) / name).write_text(body)
        file = self.guide("level") / "website.yaml"
        record = yaml.safe_load(file.read_text())
        record["catalog"]["level"] = "beginner"
        file.write_text(yaml.safe_dump(record))
        (self.guide("internal") / "website.yaml").write_text("catalog: {visibility: internal, schemaVersion: 1, title: x}")
        output = self.check(1)
        for i in range(6):
            self.assertIn(f"yaml-{i}/website.yaml", output)
        for name in ("broken/content.json", "list/content.json", "manifest/manifest.json", "child/content.json"):
            self.assertIn(name, output)
        level = next(line for line in output.splitlines() if line.startswith("level/"))
        self.assertIn("level", level.split(": ", 1)[1])
        self.assertNotIn("internal", level)
        self.assertIn("internal/website.yaml", output)

    def test_launch_targets(self):
        exact = {"source": r"^play\.grafana\.org$"}
        literal = {"source": "play.grafana.org"}
        universal = {"source": ".*"}
        neutral = {"urlPrefix": "/explore"}
        for i, (match, play, valid) in enumerate([
            ({}, False, True), (universal, False, True), (universal, True, False),
            (literal, True, True), (exact, True, True), (exact, False, False),
            ({"and": [universal, exact, neutral]}, True, True),
            ({"or": [exact, {"and": [literal, neutral]}]}, True, True),
            ({"or": [exact, neutral]}, True, False),
            ({"source": "other.org"}, False, False), ({"source": "play.*"}, True, False),
            ({"sourceIn": ["play.grafana.org"]}, True, False),
        ]):
            with self.subTest(match=match, play=play):
                directory = self.guide(str(i), match=match, play=play)
                self.check(0 if valid else 1)
                shutil.rmtree(directory)
        directory = self.guide("bad-path", match=exact, play=True)
        manifest = directory / "manifest.json"
        manifest.write_text(manifest.read_text().replace("/explore", "/other"))
        self.assertIn("startingLocation", self.check(1))
        file = self.guide("stack") / "website.yaml"
        data = yaml.safe_load(file.read_text())
        data["catalog"]["launch"]["path"] = "/explore"
        file.write_text(yaml.safe_dump(data))
        self.assertIn("stack/website.yaml", self.check(1))

    def test_conditional_heading_drift_against_git_base(self):
        branch = {"type": "conditional", "whenTrue": [dict(section("one"), title="Native")]}
        directory = self.guide("guide", blocks=[branch])
        self.assertIn("Native", self.check(0))
        # Keep temporary fixture commits independent of the developer's Git settings.
        git_env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        def snapshot():
            subprocess.run(["git", "add", "guide"], check=True)
            subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
                            "commit", "-qm", "fixture"], check=True, env=git_env)
        subprocess.run(["git", "init", "-q"], check=True)
        snapshot()
        os.environ["CATALOG_BASE_SHA"] = "HEAD"
        self.assertEqual(self.check(0), "")
        branch["whenTrue"][0]["title"] = "Updated"
        self.guide("guide", blocks=[branch])
        self.assertIn("Updated", self.check(0))
        (directory / "content.json").write_text("{")
        snapshot()
        self.guide("guide", blocks=[branch])
        self.assertIn("Updated", self.check(0))
