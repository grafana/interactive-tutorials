"""Validate standalone guide catalog metadata from the repository root."""

import json
import os
import subprocess
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator


# Pathfinder stores progress for these anonymous sections by their original
# top-level block index. Their IDs belong only to the website preview.
LEGACY_SECTIONS = {
    "find-and-investigate-your-first-insight-ml8n": (2, "navigate-to-the-entity-catalog"),
    "show-hide-rules-1l2h": (1, "steps"),
}


class PackageError(ValueError):
    """An author-facing diagnostic with the source filename."""


def parse_mapping(path, text):
    try:
        value = yaml.safe_load(text) if path.suffix == ".yaml" else json.loads(text)
    except (yaml.YAMLError, json.JSONDecodeError) as error:
        raise PackageError(f"{path}: {error}") from error
    if not isinstance(value, dict):
        raise PackageError(f"{path}: expected a mapping")
    return value


def read_mapping(path):
    try:
        return parse_mapping(path, path.read_text(encoding="utf-8"))
    except (UnicodeError, OSError) as error:
        raise PackageError(f"{path}: {error}") from error


def sections(blocks, path):
    if not isinstance(blocks, list):
        raise PackageError(f"{path}: expected a list of guide blocks")
    for block in blocks:
        if not isinstance(block, dict):
            raise PackageError(f"{path}: expected a guide block mapping")
        if block.get("type") == "section":
            if "id" in block and not isinstance(block["id"], str):
                raise PackageError(f"{path}: section id must be a string")
            yield block
        for key in ("blocks", "whenTrue", "whenFalse"):
            if key in block:
                yield from sections(block[key], path)


def required_host(match):
    """Return the host required by every branch, or '?' for unsupported rules."""
    if not isinstance(match, dict) or "sourceIn" in match:
        return "?"
    hosts = set()
    if "source" in match:
        host = match["source"]
        if host == r"^play\.grafana\.org$":
            host = "play.grafana.org"
        if host != ".*":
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


def editorial_drift(catalog, manifest, content, blocks):
    fields = [
        ("title", catalog.get("title"), "content.json title", content.get("title")),
        ("summary", catalog.get("summary"), "manifest.json description", manifest.get("description")),
        ("topic", catalog.get("topic"), "manifest.json category", manifest.get("category")),
    ]
    headings = {b.get("id"): b.get("title") for b in blocks}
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
    try:
        for name in ("website.yaml", "manifest.json", "content.json"):
            path = directory / name
            result = subprocess.run(["git", "show", f"{revision}:{path}"], capture_output=True)
            if result.returncode:
                return []
            files.append(parse_mapping(path, result.stdout.decode("utf-8")))
        catalog = files[0].get("catalog")
        if not isinstance(catalog, dict) or catalog.get("schemaVersion") != 1 or catalog.get("visibility") != "public":
            return []
        blocks = sections(files[2].get("blocks", []), directory / "content.json")
        return editorial_drift(catalog, files[1], files[2], blocks)
    except (PackageError, UnicodeError, KeyError, TypeError):
        # Historical input can predate the v1 shape. Current drift still gets reported.
        return []


def warn_drift(directory, catalog, manifest, content, blocks):
    changes = editorial_drift(catalog, manifest, content, blocks)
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


def validate_package(directory, manifest, validators):
    content_path = directory / "content.json"
    content = read_mapping(content_path)
    root_blocks = content.get("blocks", [])
    blocks = list(sections(root_blocks, content_path))
    sidecar = directory / "website.yaml"
    if not sidecar.exists():
        if blocks:
            raise PackageError(f"{sidecar}: standalone guide with sections needs catalog visibility")
        return None
    catalog = read_mapping(sidecar).get("catalog")
    if not isinstance(catalog, dict):
        raise PackageError(f"{sidecar}: catalog must be a mapping")
    visibility = catalog.get("visibility")
    if visibility not in ("internal", "public"):
        raise PackageError(f"{sidecar}: catalog.visibility must be 'internal' or 'public'")
    errors = list(validators[visibility].iter_errors(catalog))
    if errors:
        details = " | ".join(f"{e.json_path}: {e.message}" for e in errors)
        raise PackageError(f"{sidecar}: invalid catalog: {details}")
    if content.get("id") != manifest["id"]:
        raise PackageError(f"{content_path}: guide ID {content.get('id')!r} differs from manifest ID {manifest['id']!r}")
    if visibility == "internal":
        return None
    if catalog["id"] != manifest["id"]:
        raise PackageError(f"{sidecar}: guide ID {catalog['id']!r} differs from manifest ID {manifest['id']!r}")
    validate_sections(sidecar, catalog, root_blocks, blocks)
    target = catalog["launch"]
    targeting = manifest.get("targeting", {})
    if not isinstance(targeting, dict):
        raise PackageError(f"{directory}/manifest.json: targeting must be a mapping")
    host = required_host(targeting.get("match", {}))
    if target["target"] == "stack" and host is not None:
        raise PackageError(f"{sidecar}: stack launch conflicts with source targeting")
    if target["target"] == "play" and (host != "play.grafana.org" or target["path"] != manifest.get("startingLocation")):
        raise PackageError(f"{sidecar}: Play launch requires matching public Play targeting and startingLocation")
    warn_drift(directory, catalog, manifest, content, blocks)
    return catalog


def validate_sections(sidecar, catalog, root_blocks, sections):
    previews = catalog["sections"]
    legacy = LEGACY_SECTIONS.get(catalog["id"])
    if legacy:
        position, preview_id = legacy
        if (
            len(sections) != 1
            or len(previews) != 1
            or position >= len(root_blocks)
            or root_blocks[position] is not sections[0]
            or "id" in sections[0]
        ):
            raise PackageError(f"{sidecar}: saved progress requires one anonymous section at blocks[{position}]")
        if previews[0]["id"] != preview_id or previews[0]["heading"] != sections[0].get("title"):
            raise PackageError(f"{sidecar}: expected preview ID {preview_id!r} and the original section's heading")
        return

    ids = [block.get("id") for block in sections]
    if ids != [s["id"] for s in previews] or len(set(ids)) != len(ids):
        raise PackageError(f"{sidecar}: catalog section IDs must match unique content section IDs in order")


def main():
    schema = json.loads(Path("docs/schemas/website-catalog-v1.json").read_text())
    Draft202012Validator.check_schema(schema)
    validators = {branch["properties"]["visibility"]["const"]: Draft202012Validator(branch)
                  for branch in schema["oneOf"]}
    errors = []
    packages = {}
    paths = set()
    milestones = set()
    for path in sorted(Path(".").rglob("manifest.json")):
        directory = path.parent
        if any(part.startswith(".") for part in directory.parts) or not (directory / "content.json").is_file():
            continue
        try:
            manifest = read_mapping(path)
        except PackageError as error:
            errors.append(str(error))
            continue
        if manifest.get("type") in ("path", "journey"):
            paths.add(directory)
            items = manifest.get("milestones", [])
            if isinstance(items, list) and all(isinstance(item, str) for item in items):
                milestones.update(items)
            else:
                errors.append(f"{path}: milestones must be a list of IDs")
        elif manifest.get("type") == "guide":
            packages[directory] = manifest

    public = {}
    references = []
    for directory, manifest in packages.items():
        key = manifest.get("id")
        if not isinstance(key, str) or not key.strip():
            errors.append(f"{directory}/manifest.json: guide requires a nonempty string id")
            continue
        if key in milestones or paths.intersection(directory.parents):
            continue
        try:
            record = validate_package(directory, manifest, validators)
        except PackageError as error:
            errors.append(str(error))
            continue
        if record is not None:
            public.setdefault(key, []).append(directory)
            references.extend((directory, item["id"]) for item in record.get("related", []))

    for key, directories in public.items():
        if len(directories) > 1:
            errors.append(f"duplicate public guide ID {key!r}: " + ", ".join(map(str, directories)))
    for directory, key in references:
        if len(public.get(key, [])) != 1:
            errors.append(f"{directory}/website.yaml: related ID must identify one public guide: {key!r}")
    for message in errors:
        print(message, file=sys.stderr)
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
