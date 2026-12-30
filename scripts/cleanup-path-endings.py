#!/usr/bin/env python3
"""Remove guide endings that only work when a learning path is run in order.

One-off cleanup for grafana/interactive-tutorials#838. For every learning path
package (a top-level directory whose manifest.json has "type": "path"), this:

- Deletes pure next-milestone teasers: a markdown paragraph that is a single
  sentence starting "In the next milestone", "In your next milestone", or
  "In the final milestone". Sentences that only mention the next milestone in
  passing ("You use them in the next milestone.") are kept and reported, since
  they often carry an instruction.
- Deletes "More to explore" sections from content.json markdown, and
  side_journeys from website.yaml.
- Deletes the cover's "More to explore" boilerplate, and its "Troubleshooting"
  boilerplate unless a guide in the path has a hint field.
- Retitles related_journeys blocks whose items all link to learning paths
  "Related guides", and replaces template headings with the standard ones,
  in website.yaml and in content.json "Related paths" markdown.

Files are edited as text, so only the removed or changed lines appear in a
diff; every edit is checked against the same change made to the parsed data.
Wording that still names a set of guides ("this journey", "milestone") is
left for a person and listed in the report.

Usage:
    python3 scripts/cleanup-path-endings.py [--dry-run] [--exclude DIR ...]
        [--report FILE] [PATH_DIR ...]

Run from the repository root. With no PATH_DIR, every path package is processed.
"""

import argparse
import json
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("PyYAML is required: pip install pyyaml", file=sys.stderr)
    sys.exit(1)


# --- Patterns ---------------------------------------------------------------

TEASER = re.compile(r'^In (?:the|your) (?:next|final) milestone\b', re.IGNORECASE)
MENTIONS_NEXT_MILESTONE = re.compile(r'\b(?:next|final) milestone\b', re.IGNORECASE)
SENTENCE_BREAK = re.compile(r'[.!?]["\')*_]*\s+(?=[A-Z*_\[`])')
MORE_TO_EXPLORE_HEADING = re.compile(r'^#{2,4} More to explore\b', re.IGNORECASE)
ANY_HEADING = re.compile(r'^#{1,4} ')
RULE = re.compile(r'^-{3,}$')
TROUBLESHOOTING_HEADING = re.compile(r'^#{2,3} Troubleshooting\s*$')
COVER_EXPLORE_HEADING = re.compile(r'^#{2,3} More to explore\s*$', re.IGNORECASE)
BLOCK_ARRAY_KEYS = ('blocks', 'steps', 'whenTrue', 'whenFalse', 'screens')
TROUBLESHOOTING_BOILERPLATE = re.compile(
    r"^If you get stuck, we['\u2019]ve got your back[!.] Where appropriate, troubleshooting "
    r"information is just a click away\.$"
)
COVER_EXPLORE_BOILERPLATE = re.compile(
    r"^We understand you might want to explore other capabilities not strictly on "
    r"this path\. We['\u2019]ll provide you (?:with )?opportunities where it makes sense\.$"
)
RELATED_PATHS_HEADING = re.compile(r'^#{2,4} Related (?:paths|journeys)\s*$', re.IGNORECASE)
TEMPLATE_RELATED_HEADING = re.compile(
    r'^Consider taking the following (?:paths?|journeys?) '
    r'(before you start|after you complete) this (?:path|journey|one)([.:]?)$',
    re.IGNORECASE,
)
RELATED_TITLE = 'Related guides'
HEADING_BEFORE = 'Consider completing the following guides before you start.'
HEADING_AFTER = 'Consider completing the following guides next.'
MARKDOWN_LINK = re.compile(r'\]\(([^)\s]+)\)')

# The escaped form of a paragraph break inside a JSON string.
RAW_PARA = '\\n\\n'


def is_learning_path_link(link):
    return '/docs/learning-paths/' in link


def is_single_sentence(text):
    return not SENTENCE_BREAK.search(text.strip())


# --- A JSON parser that records where every value sits in the raw text ------

class Node:
    __slots__ = ('kind', 'start', 'end', 'value', 'items', 'raw_inner')

    def __init__(self, kind, start):
        self.kind, self.start = kind, start
        self.end = None
        self.value = None      # decoded value for strings and scalars
        self.items = None      # list of (key, Node) for objects, Nodes for arrays
        self.raw_inner = None  # raw text between the quotes, for strings


class SpanParser:
    def __init__(self, text):
        self.s, self.i = text, 0

    def ws(self):
        while self.i < len(self.s) and self.s[self.i] in ' \t\r\n':
            self.i += 1

    def parse(self):
        self.ws()
        node = self.value()
        self.ws()
        if self.i != len(self.s):
            raise ValueError(f'trailing data at {self.i}')
        return node

    def value(self):
        c = self.s[self.i]
        if c == '{':
            return self.obj()
        if c == '[':
            return self.arr()
        if c == '"':
            return self.string()
        return self.scalar()

    def obj(self):
        node = Node('object', self.i)
        node.items = []
        self.i += 1
        self.ws()
        if self.s[self.i] == '}':
            self.i += 1
            node.end = self.i
            return node
        while True:
            self.ws()
            key = self.string().value
            self.ws()
            assert self.s[self.i] == ':'
            self.i += 1
            self.ws()
            node.items.append((key, self.value()))
            self.ws()
            if self.s[self.i] == ',':
                self.i += 1
                continue
            assert self.s[self.i] == '}'
            self.i += 1
            node.end = self.i
            return node

    def arr(self):
        node = Node('array', self.i)
        node.items = []
        self.i += 1
        self.ws()
        if self.s[self.i] == ']':
            self.i += 1
            node.end = self.i
            return node
        while True:
            self.ws()
            node.items.append(self.value())
            self.ws()
            if self.s[self.i] == ',':
                self.i += 1
                continue
            assert self.s[self.i] == ']'
            self.i += 1
            node.end = self.i
            return node

    def string(self):
        node = Node('string', self.i)
        j = self.i + 1
        while self.s[j] != '"':
            j += 2 if self.s[j] == '\\' else 1
        node.raw_inner = self.s[self.i + 1:j]
        node.value = json.loads(self.s[self.i:j + 1])
        self.i = node.end = j + 1
        return node

    def scalar(self):
        m = re.compile(r'-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|true|false|null').match(self.s, self.i)
        node = Node('scalar', self.i)
        node.value = json.loads(m.group(0))
        self.i = node.end = m.end()
        return node


def get(node, key):
    for k, v in node.items:
        if k == key:
            return v
    return None


# --- Markdown paragraph edits ------------------------------------------------

def edit_markdown(raw_inner, ctx):
    """Return (new_raw_inner, changes) for one markdown string, or None if unchanged.

    Works on the raw (escaped) text split at paragraph breaks, so untouched
    paragraphs keep their exact escaping.
    """
    raw_paras = raw_inner.split(RAW_PARA)
    paras = [json.loads('"' + p + '"') for p in raw_paras]
    keep = [True] * len(paras)
    changes = []
    replace = {}

    i = 0
    while i < len(paras):
        text = paras[i].strip()

        if TEASER.match(text) and is_single_sentence(text):
            keep[i] = False
            changes.append(('teaser', text))
        elif MENTIONS_NEXT_MILESTONE.search(text):
            ctx.report('next_milestone_mentions', text)

        if MORE_TO_EXPLORE_HEADING.match(text):
            # The section runs to the next heading or the end of the string.
            j = i + 1
            while j < len(paras) and not ANY_HEADING.match(paras[j].strip()):
                j += 1
            if ctx.is_cover and i + 1 < len(paras) and not COVER_EXPLORE_BOILERPLATE.match(paras[i + 1].strip()) \
                    and j - i <= 2:
                ctx.report('cover_explore_not_boilerplate', ' / '.join(p.strip() for p in paras[i:j]))
            for k in range(i, j):
                keep[k] = False
            # A horizontal rule directly before the section belongs to it.
            if i > 0 and RULE.match(paras[i - 1].strip()):
                keep[i - 1] = False
            changes.append(('more_to_explore', ' / '.join(p.strip()[:80] for p in paras[i:j])))
            i = j
            continue

        if ctx.is_cover and TROUBLESHOOTING_HEADING.match(text) and i + 1 < len(paras):
            body = paras[i + 1].strip()
            if TROUBLESHOOTING_BOILERPLATE.match(body):
                if ctx.path_has_hints:
                    ctx.report('troubleshooting_kept_hints', body)
                else:
                    keep[i] = keep[i + 1] = False
                    if i > 0 and RULE.match(paras[i - 1].strip()):
                        keep[i - 1] = False
                    changes.append(('cover_troubleshooting', body))
                i += 2
                continue
            ctx.report('troubleshooting_not_boilerplate', body)

        if RELATED_PATHS_HEADING.match(text):
            j = i + 1
            while j < len(paras) and not ANY_HEADING.match(paras[j].strip()):
                j += 1
            links = [l for p in paras[i + 1:j] for l in MARKDOWN_LINK.findall(p)]
            if links and all(is_learning_path_link(l) for l in links):
                heading_text = paras[i].strip()
                level = heading_text.split(' ', 1)[0]
                new_heading = f'{level} {RELATED_TITLE}'
                if heading_text != new_heading:
                    replace[i] = new_heading
                    changes.append(('related_title', heading_text))
                if i + 1 < j:
                    lead = paras[i + 1].strip()
                    template = TEMPLATE_RELATED_HEADING.match(lead)
                    if template:
                        new_lead = HEADING_BEFORE if template.group(1).lower() == 'before you start' else HEADING_AFTER
                        if template.group(2) == ':':
                            new_lead = new_lead[:-1] + ':'
                        if lead != new_lead:
                            replace[i + 1] = new_lead
                            changes.append(('related_heading', lead))
                    elif not lead.startswith('- '):
                        ctx.report('related_heading_custom', lead)
            else:
                ctx.report('related_links_not_all_paths', ' / '.join(p.strip()[:100] for p in paras[i:j]))
            i = j
            continue

        i += 1

    # A trailing horizontal rule left behind by a removal goes too.
    kept_idx = [k for k in range(len(paras)) if keep[k]]
    while kept_idx and RULE.match(paras[kept_idx[-1]].strip()) and len(kept_idx) < len(paras):
        keep[kept_idx.pop()] = False

    if not changes:
        return None

    new_raw = []
    new_decoded = []
    for k in range(len(paras)):
        if not keep[k]:
            continue
        if k in replace:
            new_raw.append(json.dumps(replace[k], ensure_ascii=False)[1:-1])
            new_decoded.append(replace[k])
        else:
            new_raw.append(raw_paras[k])
            new_decoded.append(paras[k])
    result = RAW_PARA.join(new_raw)
    if json.loads('"' + result + '"') != '\n\n'.join(new_decoded):
        raise ValueError('paragraph split did not round-trip')
    return result, changes


# --- content.json ------------------------------------------------------------

def walk_blocks(array_node, data_list):
    """Yield (array_node, data_list, index, block_node, block_data) for every block."""
    for idx, (bnode, bdata) in enumerate(zip(array_node.items, data_list)):
        yield array_node, data_list, idx, bnode, bdata
        if bnode.kind != 'object':
            continue
        for key in BLOCK_ARRAY_KEYS:
            child = get(bnode, key)
            if child is not None and child.kind == 'array':
                yield from walk_blocks(child, bdata[key])


def process_content(path, ctx):
    raw = path.read_text(encoding='utf-8')
    root = SpanParser(raw).parse()
    data = json.loads(raw)
    blocks = get(root, 'blocks')
    if blocks is None:
        return []

    edits = []          # (start, end, replacement)
    deletions = {}      # id(array_node) -> (array_node, data_list, set of indices)
    changes = []

    for arr, dlist, idx, bnode, bdata in list(walk_blocks(blocks, data['blocks'])):
        if bnode.kind != 'object' or bdata.get('type') != 'markdown':
            continue
        cnode = get(bnode, 'content')
        if cnode is None or cnode.kind != 'string':
            continue
        result = edit_markdown(cnode.raw_inner, ctx)
        if result is None:
            continue
        new_inner, block_changes = result
        changes += block_changes
        new_text = json.loads('"' + new_inner + '"')
        if new_text.strip() == '':
            deletions.setdefault(id(arr), (arr, dlist, set()))[2].add(idx)
        else:
            edits.append((cnode.start + 1, cnode.end - 1, new_inner))
            bdata['content'] = new_text

    if ctx.is_cover:
        changes += cover_split_blocks(blocks, data['blocks'], deletions, ctx)

    for arr, dlist, indices in deletions.values():
        n = len(arr.items)
        if len(indices) == n:
            ctx.report('array_emptied', f'{path}: every block in an array was removed')
        for a, b in runs(sorted(indices)):
            if a > 0:
                edits.append((arr.items[a - 1].end, arr.items[b].end, ''))
            elif b < n - 1:
                edits.append((arr.items[a].start, arr.items[b + 1].start, ''))
            else:
                edits.append((arr.start, arr.end, '[]'))
        for k in sorted(indices, reverse=True):
            del dlist[k]

    if not edits:
        return []

    new_raw = apply_edits(raw, edits)
    if json.loads(new_raw) != data:
        raise ValueError(f'{path}: text edit does not match the data edit')
    ctx.write(path, new_raw)
    return changes


def block_arrays(array_node, data_list):
    yield array_node, data_list
    for bnode, bdata in zip(array_node.items, data_list):
        if bnode.kind != 'object':
            continue
        for key in BLOCK_ARRAY_KEYS:
            child = get(bnode, key)
            if child is not None and child.kind == 'array':
                yield from block_arrays(child, bdata[key])


def cover_split_blocks(blocks, data_blocks, deletions, ctx):
    """Remove cover boilerplate whose heading and body are separate blocks."""
    changes = []
    for arr, dlist in block_arrays(blocks, data_blocks):
        texts = []
        for bdata in dlist:
            c = bdata.get('content') if bdata.get('type') == 'markdown' else None
            # Ignore a leading horizontal rule, as in "---\n\n### Troubleshooting".
            paras = [p.strip() for p in c.split('\n\n')] if isinstance(c, str) else []
            if paras and RULE.match(paras[0]):
                paras = paras[1:]
            texts.append('\n\n'.join(paras) if paras else None)
        gone = deletions.get(id(arr), (arr, dlist, set()))[2]
        for idx, t in enumerate(texts):
            if t is None or idx in gone:
                continue
            kind = None
            if TROUBLESHOOTING_BOILERPLATE.match(t):
                if ctx.path_has_hints:
                    ctx.report('troubleshooting_kept_hints', t)
                    continue
                kind, heading = 'cover_troubleshooting', TROUBLESHOOTING_HEADING
            elif COVER_EXPLORE_BOILERPLATE.match(t):
                kind, heading = 'more_to_explore', COVER_EXPLORE_HEADING
            if not kind:
                continue
            gone.add(idx)
            changes.append((kind, t))
            if idx > 0 and texts[idx - 1] and heading.match(texts[idx - 1]):
                gone.add(idx - 1)
        if gone:
            deletions[id(arr)] = (arr, dlist, gone)
    return changes


def runs(indices):
    start = prev = None
    for k in indices:
        if start is None:
            start = prev = k
        elif k == prev + 1:
            prev = k
        else:
            yield start, prev
            start = prev = k
    if start is not None:
        yield start, prev


def apply_edits(raw, edits):
    edits.sort()
    for (s1, e1, _), (s2, _, _) in zip(edits, edits[1:]):
        if s2 < e1:
            raise ValueError('overlapping edits')
    out, pos = [], 0
    for s, e, rep in edits:
        out += [raw[pos:s], rep]
        pos = e
    out.append(raw[pos:])
    return ''.join(out)


# --- website.yaml ------------------------------------------------------------

def top_level_block(lines, key):
    """Return (start, end) line indices of a top-level key and its indented body."""
    for n, line in enumerate(lines):
        if line.startswith(key + ':'):
            end = n + 1
            while end < len(lines) and (lines[end] == '' or lines[end].startswith((' ', '-', '#'))):
                end += 1
            while end > n + 1 and lines[end - 1] == '':
                end -= 1
            return n, end
    return None


def process_website_yaml(path, ctx):
    raw = path.read_text(encoding='utf-8')
    data = yaml.safe_load(raw) or {}
    lines = raw.split('\n')
    changes = []

    span = top_level_block(lines, 'side_journeys')
    if span:
        del lines[span[0]:span[1]]
        data.pop('side_journeys', None)
        changes.append(('side_journeys', path.as_posix()))

    related = data.get('related_journeys') or {}
    items = related.get('items') or []
    span = top_level_block(lines, 'related_journeys')
    if span and items:
        if all(is_learning_path_link(i.get('link', '')) for i in items):
            for n in range(span[0] + 1, span[1]):
                m = re.match(r'^(\s+)(title|heading):\s*(.*)$', lines[n])
                if not m:
                    continue
                indent, field, _ = m.groups()
                if field == 'title' and related.get('title') != RELATED_TITLE:
                    changes.append(('related_title', related.get('title')))
                    lines[n] = f'{indent}title: {RELATED_TITLE}'
                    related['title'] = RELATED_TITLE
                elif field == 'heading':
                    heading = related.get('heading') or ''
                    template = TEMPLATE_RELATED_HEADING.match(heading.strip())
                    if template:
                        new = HEADING_BEFORE if template.group(1).lower() == 'before you start' else HEADING_AFTER
                        if new != heading:
                            changes.append(('related_heading', heading))
                            lines[n] = f'{indent}heading: {new}'
                            related['heading'] = new
                    elif heading:
                        ctx.report('related_heading_custom', f'{path}: {heading}')
        else:
            ctx.report('related_links_not_all_paths',
                       f"{path}: {related.get('title')} | {related.get('heading')}")

    if not changes:
        return []
    new_raw = '\n'.join(lines)
    if (yaml.safe_load(new_raw) or {}) != data:
        raise ValueError(f'{path}: text edit does not match the data edit')
    ctx.write(path, new_raw)
    return changes


# --- Driver ------------------------------------------------------------------

class Context:
    def __init__(self, dry_run):
        self.dry_run = dry_run
        self.findings = {}
        self.file = None
        self.is_cover = False
        self.path_has_hints = False

    def report(self, kind, text):
        self.findings.setdefault(kind, []).append(f'{self.file}: {text}')

    def write(self, path, text):
        if not self.dry_run:
            path.write_text(text, encoding='utf-8')


def path_packages(root):
    for manifest in sorted(root.glob('*/manifest.json')):
        try:
            if json.loads(manifest.read_text(encoding='utf-8')).get('type') == 'path':
                yield manifest.parent
        except json.JSONDecodeError:
            continue


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('paths', nargs='*', help='path package directories (default: all)')
    ap.add_argument('--exclude', nargs='*', default=[], help='path package directories to skip')
    ap.add_argument('--dry-run', action='store_true', help='report changes without writing files')
    ap.add_argument('--report', help='write a Markdown report of changes and items for review')
    args = ap.parse_args()

    root = Path('.')
    packages = [Path(p) for p in args.paths] if args.paths else list(path_packages(root))
    packages = [p for p in packages if p.name not in set(args.exclude)]
    ctx = Context(args.dry_run)
    totals, files_changed = {}, 0

    for pkg in packages:
        ctx.path_has_hints = any('"hint"' in f.read_text(encoding='utf-8') for f in pkg.rglob('content.json'))
        for f in sorted(pkg.rglob('content.json')):
            ctx.file, ctx.is_cover = f.as_posix(), f.parent == pkg
            changes = process_content(f, ctx)
            files_changed += bool(changes)
            for kind, _ in changes:
                totals[kind] = totals.get(kind, 0) + 1
        for f in sorted(pkg.rglob('website.yaml')):
            ctx.file, ctx.is_cover = f.as_posix(), f.parent == pkg
            changes = process_website_yaml(f, ctx)
            files_changed += bool(changes)
            for kind, _ in changes:
                totals[kind] = totals.get(kind, 0) + 1

    print(f"{'Would change' if args.dry_run else 'Changed'} {files_changed} files in {len(packages)} paths")
    for kind, n in sorted(totals.items()):
        print(f'  {kind}: {n}')
    for kind, items in sorted(ctx.findings.items()):
        print(f'  review {kind}: {len(items)}')

    if args.report:
        out = ['# Path endings cleanup report', '',
               f'{files_changed} files in {len(packages)} paths.', '', '## Changes', '']
        out += [f'- {kind}: {n}' for kind, n in sorted(totals.items())]
        for kind, items in sorted(ctx.findings.items()):
            out += ['', f'## Review: {kind} ({len(items)})', '']
            out += [f'- {item}' for item in items]
        Path(args.report).write_text('\n'.join(out) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
