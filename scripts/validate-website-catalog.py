"""Validate standalone guide catalog metadata from the repository root."""

import json
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator


def sections(blocks):
    for block in blocks:
        if block.get("type") == "section":
            yield block
        yield from sections(block.get("blocks", []))


def required_host(match):
    """Return the host required by every branch, or '?' for unsupported rules."""
    if not isinstance(match, dict) or "sourceIn" in match:
        return "?"
    hosts = set()
    if "source" in match:
        host = match["source"]
        hosts.add(host if isinstance(host, str) and host else "?")
    for op in ("and", "or"):
        if op not in match:
            continue
        if not isinstance(match[op], list):
            return "?"
        values = {required_host(child) for child in match[op]}
        if op == "and":
            values.discard(None)
        if len(values) > 1:
            return "?"
        hosts.update(values - {None})
    return next(iter(hosts), None) if len(hosts) <= 1 else "?"


def validate_package(directory, manifest, validator):
    content = json.loads((directory / "content.json").read_text())
    blocks = list(sections(content.get("blocks", [])))
    sidecar = directory / "website.yaml"
    if not sidecar.exists():
        if blocks:
            yield "standalone guide with sections needs catalog visibility"
        return
    catalog = (yaml.safe_load(sidecar.read_text()) or {}).get("catalog")
    errors = list(validator.iter_errors(catalog))
    if errors:
        details = errors[0].context or errors
        yield "invalid catalog: " + " | ".join(e.message for e in details)
        return
    if catalog["visibility"] == "internal":
        return
    if catalog["id"] != manifest["id"] or content.get("id") != manifest["id"]:
        yield "guide IDs must agree"
    ids = [b.get("id") for b in blocks]
    if len(set(ids)) != len(ids) or ids != [s["id"] for s in catalog["sections"]]:
        yield "catalog section IDs must match unique content section IDs in order"
    target = catalog["launch"]
    host = required_host(manifest.get("targeting", {}).get("match", {}))
    if target["target"] == "stack" and host is not None:
        yield "stack launch conflicts with source targeting"
    if target["target"] == "play" and (host != "play.grafana.org" or target["path"] != manifest.get("startingLocation")):
        yield "Play launch requires matching public Play targeting and startingLocation"


def main():
    schema = json.loads(Path("docs/schemas/website-catalog-v1.json").read_text())
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    packages = {p.parent: json.loads(p.read_text()) for p in Path(".").rglob("manifest.json")
                if (p.parent / "content.json").is_file() and not any(part.startswith(".") for part in p.parts)}
    paths = {p for p, m in packages.items() if m.get("type") in ("path", "journey")}
    milestones = {item for p in paths for item in packages[p].get("milestones", [])}
    failed = False
    for directory, manifest in sorted(packages.items()):
        if manifest.get("type") != "guide" or manifest["id"] in milestones or paths.intersection(directory.parents):
            continue
        for error in validate_package(directory, manifest, validator):
            print(f"{directory}/website.yaml: {error}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
