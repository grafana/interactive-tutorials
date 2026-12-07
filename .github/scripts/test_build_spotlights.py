import json
from pathlib import Path
import tempfile
import unittest

from build_spotlights import build


class TeamFilesTest(unittest.TestCase):
    def test_aggregation_and_conflicts(self):
        catalog = {"guide": {"type": "guide", "path": "guide/"}}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = {"path": "/a", "additionalPaths": ["/b"], "heading": "First", "guides": ["guide"]}
            second = {"path": "/c", "heading": "Second", "guides": ["guide"]}
            (root / "a.json").write_text(json.dumps([first]))
            (root / "b.json").write_text(json.dumps([second]))
            self.assertEqual(build(root, catalog), {"schemaVersion": 1, "spotlights": [first, second]})
            for overrides in ({"path": "/b/"}, {"path": "/a/./"}, {"path": "/a/../b"}, {"guides": ["missing"]}, {"schedule": {"startDate": "tomorrow"}},
                              {"popOut": "yes"}, {"popOutVersion": 2}, {"popOut": False, "popOutVersion": 2},
                              {"popOut": True, "popOutVersion": 0}, {"popOut": True, "popOutVersion": True}, {"popOut": True, "popOutVersion": 1.5},
                              {"popOutCohorts": ["a"]}, {"popOut": False, "popOutCohorts": ["a"]}, {"popOut": True, "popOutCohorts": []},
                              {"popOut": True, "popOutCohorts": "a"}, {"popOut": True, "popOutCohorts": ["a", "a"]},
                              {"popOut": True, "popOutCohorts": [" a"]}, {"popOut": True, "popOutCohorts": [""]},
                              {"popOut": True, "popOutCohorts": [1]}, {"popOut": True, "popOutCohorts": [str(n) for n in range(21)]}):
                with self.subTest(overrides=overrides):
                    (root / "b.json").write_text(json.dumps([second | overrides]))
                    with self.assertRaises(ValueError):
                        build(root, catalog)
            for overrides in ({"popOut": False}, {"popOut": True}, {"popOut": True, "popOutVersion": 3},
                              {"popOut": True, "popOutCohorts": ["new-user", "k8s"]}):
                with self.subTest(overrides=overrides):
                    (root / "b.json").write_text(json.dumps([second | overrides]))
                    self.assertEqual(build(root, catalog)["spotlights"], [first, second | overrides])
            (root / "b.json").unlink()
            self.assertEqual(build(root, catalog)["spotlights"], [first])

    def test_nested_members_and_wire_fixture(self):
        catalog = {"course": {"type": "path", "path": "course/", "milestones": ["step"],
                              "tracks": [{"guides": ["track-step"]}]}}
        for guide in ("step", "track-step", "course/chapter", "solo"):
            catalog[guide] = {"type": "guide", "path": guide + "/"}
        fixture = json.loads((Path(__file__).parent / "testdata/spotlights-v1.json").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            team = root / "team.json"
            team.write_text(json.dumps(fixture["spotlights"]))
            self.assertEqual(build(root, catalog), fixture)
            for member in ("step", "track-step", "course/chapter"):
                team.write_text(json.dumps([dict(fixture["spotlights"][0], guides=[member])]))
                with self.assertRaisesRegex(ValueError, "standalone"):
                    build(root, catalog)

    def test_schema_ties_version_to_pop_out(self):
        schema = json.loads((Path(__file__).parents[2] / "docs/spotlight-index-v1.schema.json").read_text())
        spotlight = schema["$defs"]["spotlight"]
        self.assertEqual(spotlight["if"], {"anyOf": [{"required": ["popOutVersion"]}, {"required": ["popOutCohorts"]}]})
        self.assertEqual(spotlight["then"], {"required": ["popOut"], "properties": {"popOut": {"const": True}}})

    def test_expired_claim_warns(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "team.json").write_text(json.dumps([{
                "path": "/", "heading": "Past", "guides": ["solo"],
                "schedule": {"endDate": "2000-01-01"}
            }]))
            with self.assertWarnsRegex(UserWarning, "expired spotlight"):
                build(root, {"solo": {"type": "guide", "path": "solo/"}})
