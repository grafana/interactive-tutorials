---
alwaysApply: true
description: Overview of this repository and task routing for AI agents.
---
- Security issues should be reported via [Grafana's security issue reporting page](https://grafana.com/legal/report-a-security-issue/) and not directly in this repository.

# Interactive Guides Repository

This repository contains interactive Grafana guides in JSON format. Each guide lives in its own directory with a `content.json` file defining the guide structure and a `manifest.json` file whose `targeting.match` controls where the guide is recommended. (`index.json` is frozen and no longer edited per guide -- a CI check fails any PR that changes it.)

Full reference documentation lives in `docs/`. AI-oriented references live in `.cursor/`.

## Critical Rules

1. **Use `navmenu-open`** for any step targeting navigation menu elements
2. **Use stable selectors** -- follow the [selector strategy](https://github.com/grafana/grafana-pathfinder-app/blob/main/docs/developer/interactive-examples/selectors-reference.md#selector-strategy) and verify the target in each supported locale
3. **No markdown titles in guides** -- the guide `title` is rendered by the app frame; a leading `## Title` duplicates it
4. **No multistep singletons** -- a `multistep` with one step must be a plain `interactive` block
5. **Include `exists-reftarget` for selector-targeting steps** -- the repo convention is to list `exists-reftarget` in the `requirements` array for any block or step with a `reftarget`.
6. **Use sections, not markdown headers** -- group steps with `section` blocks, not `##` headings
7. **Include page requirements** -- page-specific actions need `on-page:/path`
8. **Verify state changes** -- use `verify` after save/create operations
9. **Keep prose brief** -- guides render in a sidebar; be direct and action-oriented
10. **Action-focused content** -- "Save your configuration" not "The save button can be clicked"
11. **Connect requirements and objectives** -- if section 1 creates a resource, section 2 should require it
12. **Tooltips** -- under 250 characters, one sentence, don't name the highlighted element
13. **`doIt: false` for secrets** -- never automate filling passwords, tokens, or API keys
14. **Section bookends** -- each `section` needs a 1-sentence "what you'll do" intro markdown block **immediately before** the section and a 1-sentence "what you learned" summary markdown block **immediately after** it. Do not put those bookends inside the `section` -- Pathfinder often numbers in-section markdown as a step. You may omit the intro when a pre-section markdown line already covers the goal (for example "To ..., complete the following steps:").
15. **Bold only GUI names** -- "Click **Save & test**" not "Click the **Save & test** button"
16. **`skippable: true` for conditional steps** -- use for permission-gated steps and optional/conditional fields
17. **No focus-before-formfill** -- `highlight` on an input with `doIt: true` is a no-op; use `formfill` instead, or set `doIt: false`
18. **`schemaVersion` is optional** -- if included, use `"schemaVersion": "1.1.0"`; the schema defaults to `"1.1.0"` when omitted
19. **`popout` requires `targetvalue`** -- `popout` actions MUST set `targetvalue` to exactly `"sidebar"` or `"floating"`; the schema rejects any other value, and `popout` is not allowed inside `guided` blocks
20. **Use `openGuide`, not `?doc=`** -- to chain a follow-up guide after a `navigate` step, set `openGuide: "bundled:<guide-id>"` on the interactive block; the legacy `?doc=` query param is back-compat only
21. **Use supported lazy discovery** -- for targets absent until scrolling, set `lazyRender: true` and a verified `scrollContainer` (often `#pageContent` with the Grafana sidebar open) on the `interactive` block or the `guided` step; both support it. Choose `guided` only when the learner's own action must be observed, not to get scrolling. See [Guided interactions](https://github.com/grafana/grafana-pathfinder-app/blob/main/docs/developer/interactive-examples/guided-interactions.md#lazy-targets).

## Task Routing

| Task | Read First | Deep References |
|------|-----------|-----------------|
| Author/edit a guide | [authoring-guide.mdc](.cursor/authoring-guide.mdc) | [common-workflows.mdc](.cursor/common-workflows.mdc), [tutorial-patterns.mdc](.cursor/tutorial-patterns.mdc), [proven-patterns.mdc](.cursor/proven-patterns.mdc), [complete-example-tutorial.mdc](.cursor/complete-example-tutorial.mdc), [best-practices.mdc](.cursor/best-practices.mdc), `shared/snippets/`, `docs/` |
| Audit an existing guide | [audit-guide](.cursor/skills/audit-guide/SKILL.md) skill | [/lint](.cursor/commands/lint.md), [/check](.cursor/commands/check.md), [/attack](.cursor/commands/attack.md), [best-practices.mdc](.cursor/best-practices.mdc) |
| Update/modify an existing guide | [update-guide](.cursor/skills/update-guide/SKILL.md) skill | [authoring-guide.mdc](.cursor/authoring-guide.mdc), [best-practices.mdc](.cursor/best-practices.mdc), [review-guide-pr.mdc](.cursor/review-guide-pr.mdc) |
| Review a guide PR | [review-guide-pr.mdc](.cursor/review-guide-pr.mdc) | [authoring-guide.mdc](.cursor/authoring-guide.mdc), [best-practices.mdc](.cursor/best-practices.mdc), [edge-cases-and-troubleshooting.mdc](.cursor/edge-cases-and-troubleshooting.mdc), `docs/` |
| Review a learning path PR | [/review-learning-path-pr](.cursor/commands/review-learning-path-pr.md) | [review-learning-path](.cursor/skills/review-learning-path/SKILL.md), [audit-guide](.cursor/skills/audit-guide/SKILL.md), [review-guide-pr.mdc](.cursor/review-guide-pr.mdc) |
| Preflight a learning path (before PR) | [/preflight-learning-path](.cursor/commands/preflight-learning-path.md) | [preflight-learning-path](.cursor/skills/preflight-learning-path/SKILL.md), [audit-guide](.cursor/skills/audit-guide/SKILL.md), [review-learning-path](.cursor/skills/review-learning-path/SKILL.md) |
| Author a learning path (docs writers) | [docs/learning-path-authoring.md](docs/learning-path-authoring.md) | [learning-path workflows](.cursor/learning-path-workflows/workflows.md), [/create-learning-path](.cursor/commands/create-learning-path.md), [/build-interactive-lj](.cursor/commands/build-interactive-lj.md) |
| Decision trees & code smells | [best-practices.mdc](.cursor/best-practices.mdc) | [authoring-guide.mdc](.cursor/authoring-guide.mdc), `docs/` |
| Author with Pathfinder tools (MCP, CLI, e2e runner) | [authoring-guide.mdc](.cursor/authoring-guide.mdc#pathfinder-authoring-tools) | [docs/pr-e2e-testing.md](docs/pr-e2e-testing.md), [MCP server](https://github.com/grafana/grafana-pathfinder-app/blob/main/docs/developer/MCP_SERVER.md), [CLI tools](https://github.com/grafana/grafana-pathfinder-app/blob/main/docs/developer/CLI_TOOLS.md) |
| Create new guide | `/new` command | [authoring-guide.mdc](.cursor/authoring-guide.mdc), [complete-example-tutorial.mdc](.cursor/complete-example-tutorial.mdc) |
| Validate guide | `/lint`, `/check`, `/attack` commands | [authoring-guide.mdc](.cursor/authoring-guide.mdc), [best-practices.mdc](.cursor/best-practices.mdc) |
| Feature guides on specific Grafana pages | [Page spotlight reference](docs/spotlight-reference.md) | `spotlight/<team>.json` |
| Make a guide recommended | [how-to-write-recommendations.mdc](.cursor/how-to-write-recommendations.mdc) | `manifest.json`, [docs/manifest-reference.md](docs/manifest-reference.md) |
| Write/edit manifest.json | [docs/manifest-reference.md](docs/manifest-reference.md) | [authoring-guide.mdc](.cursor/authoring-guide.mdc) |
| Understand the system | [system-architecture.mdc](.cursor/system-architecture.mdc) | `docs/` |
| Generate / migrate from source | [autogen-guide](.cursor/skills/autogen-guide/SKILL.md), [autogen-guide-dashboard](.cursor/skills/autogen-guide-dashboard/SKILL.md), [migrate-guide](.cursor/skills/migrate-guide/SKILL.md) | [shared/critical-rules.md](.cursor/skills/shared/critical-rules.md) |

## Reference Documentation (`docs/`)

| Document | Purpose |
|----------|---------|
| [learning-path-authoring.md](docs/learning-path-authoring.md) | Docs-team entry point for interactive learning paths |
| [JSON guide format](https://github.com/grafana/grafana-pathfinder-app/blob/main/docs/developer/interactive-examples/json-guide-format.md) | Block types, properties, and guide structure |
| [Interactive types](https://github.com/grafana/grafana-pathfinder-app/blob/main/docs/developer/interactive-examples/interactive-types.md) | Action type behavior: `highlight`, `button`, `formfill`, `navigate`, `hover`, `noop`, `popout` |
| [Requirements reference](https://github.com/grafana/grafana-pathfinder-app/blob/main/docs/developer/interactive-examples/requirements-reference.md) | All requirement types (fixed + parameterized) |
| [selectors-and-testids.md](docs/selectors-and-testids.md) | Local Grafana selector examples |
| [Guided interactions](https://github.com/grafana/grafana-pathfinder-app/blob/main/docs/developer/interactive-examples/guided-interactions.md) | Guided block deep dive |
| [manifest-reference.md](docs/manifest-reference.md) | Manifest field reference and derivation rules |
| [website-yaml-reference.md](docs/website-yaml-reference.md) | Learning Hub metadata in `website.yaml` |

## Historical Context

| Path | What |
|------|------|
| [`docs/history/`](docs/history/) | Completed project records (package migration, recommendation deduplication). Not needed for day-to-day work — consult only when investigating past design decisions or PR provenance. Do not use material from this directory as a basis for building new features. |

## Shared Content (`shared/`)

| Path | Purpose |
|------|---------|
| [shared/snippets/](shared/snippets/) | Pre-tested JSON blocks for common Grafana UI patterns (nav, save dashboard, datasource picker, tab navigation, drilldown nav, etc.) — copy and adapt rather than writing from scratch |
| [shared/templates/tutorial-datasources.json](shared/templates/tutorial-datasources.json) | Reusable tutorial data source template |

## Commands

| Command | Purpose |
|---------|---------|
| [/new](.cursor/commands/new.md) | Create a new guide from scratch |
| [/lint](.cursor/commands/lint.md) | Validate guide JSON structure |
| [/check](.cursor/commands/check.md) | Check guide quality against best practices |
| [/attack](.cursor/commands/attack.md) | Find issues by simulating confused users |
| [/create-learning-path](.cursor/commands/create-learning-path.md) | Create a new interactive learning path from scratch |
| [/build-interactive-lj](.cursor/commands/build-interactive-lj.md) | Convert an existing website learning path to an interactive package |
| [/preflight-learning-path](.cursor/commands/preflight-learning-path.md) | Author pre-PR self-review for a learning path (mirrors review checks + shared claim-check, then optional fixes) |
| [/review-learning-path-pr](.cursor/commands/review-learning-path-pr.md) | Full learning path PR review (audit, consistency, Playwright, Pathfinder, GitHub submit) |

## Skills

Multi-phase workflow skills with their own `SKILL.md` files. Skills write intermediate artifacts to `{output_dir}/assets/`; see [.cursor/skills/skill-memory.md](.cursor/skills/skill-memory.md) for the shared convention.

- [.cursor/skills/autogen-guide/](.cursor/skills/autogen-guide/SKILL.md) — generate a guide from React/TypeScript source
- [.cursor/skills/autogen-guide-dashboard/](.cursor/skills/autogen-guide-dashboard/SKILL.md) — generate from a Grafana dashboard JSON
- [.cursor/skills/audit-guide/](.cursor/skills/audit-guide/SKILL.md) — comprehensive read-only audit (structural + semantic + adversarial) producing one prioritised report
- [.cursor/skills/update-guide/](.cursor/skills/update-guide/SKILL.md) — modify an existing guide with a planning checkpoint, review pass, and CLI-validated rollback
- [.cursor/skills/migrate-guide/](.cursor/skills/migrate-guide/SKILL.md) — migrate a guide or learning path to the Pathfinder package format
- [.cursor/skills/review-learning-path/](.cursor/skills/review-learning-path/SKILL.md) — human-guided learning path PR review (five-phase coach)
- [.cursor/skills/preflight-learning-path/](.cursor/skills/preflight-learning-path/SKILL.md) — author pre-PR self-review for a learning path

## Pathfinder source

This repo's content is rendered by the Grafana Pathfinder app. Authoritative schemas, action handlers, and block parsers live in [`grafana-pathfinder-app`](https://github.com/grafana/grafana-pathfinder-app):

- `src/types/json-guide.types.ts` — TypeScript types for all blocks
- `src/types/json-guide.schema.ts` — Zod schemas (current `schemaVersion: "1.1.0"`)
- `src/types/requirements.types.ts` — requirement vocabulary
- `src/interactive-engine/action-handlers/` — action handlers (button, formfill, navigate, hover, popout, guided)
- `src/cli/utils/block-registry.ts` — `CLI_EXCLUDED_BLOCK_TYPES` (`grot-guide` and `snippet-ref` are authored in the block editor, not the CLI)

Discover the current schema and requirement vocabulary from the tools rather than from copied tables: `pathfinder-cli schema --list` and `pathfinder-cli requirements list`, or `pathfinder_get_schema` in the authoring MCP (`npx pathfinder-cli mcp`; see [Pathfinder authoring tools](.cursor/authoring-guide.mdc#pathfinder-authoring-tools)).

If a doc here disagrees with the schema, the schema wins. Validate locally from **this repository's root**, pointing at a built `grafana-pathfinder-app` checkout — `.` must resolve to this repo:

```bash
node {pathfinder-app}/dist/cli/cli/index.js validate --packages .
```

This form is depth-1 only: it reaches the 128 immediate children that hold a `content.json`, not the 665 packages in the tree, so a nested milestone package is skipped in silence. Run it from the wrong root and it fails loudly (`No package directories found`) rather than false-passing; it is `build-stats` and `build-repository` that discover recursively and would quietly operate on Pathfinder's own manifests. The repo-wide enumeration loop and the working directory rules for those two commands live in [docs/manifest-reference.md](docs/manifest-reference.md#validation).

## Committing and pushing

Branch protection on this repository enforces **verified commit signatures** as a push rule. An unsigned commit is not rejected when you make it — it is rejected by the remote at push time, with `GH013: Repository rule violations found` naming each offending SHA. Fixing it after the fact means rewriting the commit, which changes its SHA and can leave local tooling holding a diverged ref.

So: leave `commit.gpgsign` enabled and never disable it for a commit here (no `-c commit.gpgsign=false`, no `--no-gpg-sign`). Check before pushing with `git log --pretty='%h %G? %s' main..HEAD` — every commit must show `G`.

## Maintaining this file

Keep this file for knowledge useful to almost every future agent session in this project.
Do not repeat what the codebase already shows; point to the authoritative file or command instead.
Prefer rewriting or pruning existing entries over appending new ones.
When updating this file, preserve this bar for all agents and keep entries concise.
