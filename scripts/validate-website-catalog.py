"""Validate standalone guide catalog metadata from the repository root."""

import json
import os
import subprocess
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


def editorial_drift(catalog, manifest, content):
    fields = [
        ("title", catalog.get("title"), "content.json title", content.get("title")),
        ("summary", catalog.get("summary"), "manifest.json description", manifest.get("description")),
        ("topic", catalog.get("topic"), "manifest.json category", manifest.get("category")),
    ]
    headings = {b.get("id"): b.get("title") for b in sections(content.get("blocks", []))}
    for section in catalog.get("sections", []):
        key = section["id"]
        fields.append((f"section {key} heading", section["heading"], f"content.json section {key} title", headings.get(key)))
    differences = []
    for name, authored, source, native in fields:
        if native is None:
            continue
        if isinstance(authored, str):
            authored = authored.strip()
        if isinstance(native, str):
            native = native.strip()
        if authored != native:
            differences.append((name, authored, source, native))
    return differences


def prior_drift(directory, revision):
    """Compare against the PR base only for guides that currently have drift."""
    files = []
    for name in ("website.yaml", "manifest.json", "content.json"):
        result = subprocess.run(["git", "show", f"{revision}:{directory / name}"], capture_output=True, text=True)
        if result.returncode:
            return []
        files.append(yaml.safe_load(result.stdout) if name.endswith(".yaml") else json.loads(result.stdout))
    catalog = files[0].get("catalog") if isinstance(files[0], dict) else None
    if not isinstance(catalog, dict) or catalog.get("schemaVersion") != 1 or catalog.get("visibility") != "public":
        return []
    return editorial_drift(catalog, *files[1:])


def warn_drift(directory, catalog, manifest, content):
    changes = editorial_drift(catalog, manifest, content)
    base = os.getenv("CATALOG_BASE_SHA")
    previous = prior_drift(directory, base) if changes and base else []
    for field in changes:
        if field in previous:
            continue
        name, authored, source, native = field
        message = f"website.yaml {name} = {authored!r}; {source} = {native!r}"
        path = str(directory / "website.yaml")
        if os.getenv("GITHUB_ACTIONS") == "true":
            path = path.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A").replace(":", "%3A").replace(",", "%2C")
            message = message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
            print(f"::warning file={path}::{message}")
        else:
            print(f"warning: {path}: {message}", file=sys.stderr)


def validate_package(directory, manifest, validator, guide_ids):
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
    if not manifest.get("id") or content.get("id") != manifest.get("id"):
        yield f"guide ID mismatch: manifest.json {manifest.get('id')!r}, content.json {content.get('id')!r}"
    if catalog["visibility"] == "internal":
        return
    if catalog["id"] != manifest.get("id"):
        yield f"guide ID mismatch: website.yaml {catalog['id']!r}, manifest.json {manifest.get('id')!r}"
    for related in catalog.get("related", []):
        if related["id"] not in guide_ids:
            yield f"unknown related guide ID: {related['id']!r}"
    warn_drift(directory, catalog, manifest, content)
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
    guide_ids = {m["id"] for m in packages.values() if m.get("type") == "guide" and isinstance(m.get("id"), str)}
    failed = False
    for directory, manifest in sorted(packages.items()):
        if manifest.get("type") != "guide":
            continue
        if not isinstance(manifest.get("id"), str) or not manifest["id"].strip():
            print(f"{directory}/manifest.json: guide requires a nonempty string id", file=sys.stderr)
            failed = True
            continue
        if manifest["id"] in milestones or paths.intersection(directory.parents):
            continue
        for error in validate_package(directory, manifest, validator, guide_ids):
            print(f"{directory}/website.yaml: {error}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
