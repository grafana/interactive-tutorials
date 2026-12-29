# /build-interactive-lj

Convert an existing markdown learning path into a complete interactive package in the interactive-tutorials repo. Reads the learning path markdown in the website repo as the source, then creates all `content.json`, `manifest.json`, and `website.yaml` files in interactive-tutorials. The `website.yaml` files capture the front matter from the existing learning path markdown so the package carries its own website metadata. The website repo is read-only — this command never modifies it, and the existing markdown stays in place.

> **Creating a brand-new learning path?** Use `/create-learning-path` instead.

---

## Input

Ask the user for the **learning path slug** (the folder name from `website/content/docs/learning-paths/`).

---

## Workflow

Follow these phases in order:

1. **Validate environment.** Confirm the `interactive-tutorials` repo is writable and the `website` repo is readable in the workspace (website is a read-only source), and that Playwright MCP is available.
2. **Read existing milestones and feature docs.** Locate the learning path in `website/content/docs/learning-paths/[slug]/`. List every milestone directory. Then read the canonical Grafana docs for every product/feature referenced in the milestones — these are the authoritative source for all factual claims.
3. **Scaffold content files.** Create `content.json` for every milestone in the interactive-tutorials repo — interactive blocks for UI steps, markdown blocks for conceptual content. Because the website markdown is no longer used to render this learning path, capture all conceptual prose from each milestone's `index.md` body as markdown blocks so no content is lost. If that prose contains `![alt](url)` image markdown, or the source page has a screenshot/video, gate it for website-only rendering rather than dropping it — see [Screenshots and videos](../../docs/learning-path-authoring.md#screenshots-and-videos-website-only-in-pathfinder) for the wrap / dual-branch mechanics. Don't gate plain YouTube text links or `website.yaml` `cta.image`. Extract `related_journeys` and `cta.troubleshooting` from each existing `index.md` and include them as markdown blocks; don't carry over `side_journeys` (see Critical Rule 7). Apply the [path ending rules](#path-ending-rules) to everything you carry over. **Exception: the `business-value` milestone gets markdown blocks only — no interactive blocks, sections, or guided blocks (see Critical Rule 5 for the `conditional` carve-out).**
4. **Create website metadata files.** Create a `website.yaml` for the path and each milestone, derived from the front matter of the corresponding website markdown files. Map the path `_index.md` front matter into the path-level `website.yaml` and each milestone `index.md` front matter into that milestone's `website.yaml` (for example, `title` → `menuTitle`, plus `description`, `weight`, step ordering, `cta`, and `related_journeys`). Don't copy `side_journeys`. These files take the place of the markdown front matter as the package's source of website metadata; the website markdown itself stays unchanged. Refer to `docs/website-yaml-reference.md`.
5. **Generate manifests.** Create `manifest.json` for the path (`type: "path"`, milestones array, targeting) and each milestone (`type: "guide"`, depends/recommends chain). Refer to `docs/manifest-reference.md`. **Exception: exclude `business-value` from the path-level `milestones` array.** The `business-value` milestone still gets its own `manifest.json` with `depends: []` and `recommends: ["[slug]-[first-interactive-milestone]"]`, but it is not a registered stop on the path.
6. **Discover selectors.** Use Playwright at `learn.grafana.net` to find stable CSS selectors for each interactive element. The user must log in through the Playwright browser window (Okta SAML).
7. **Test in Pathfinder.** Tell the user which `content.json` to import into the Block Editor at `learn.grafana.net/?pathfinder-dev=true`. Wait for their feedback on each "Show me" / "Do it" button. Fix broken selectors based on their reports.
8. **Verify and wrap up.** Cross-check all factual claims against live docs. Update `.github/CODEOWNERS`. Provide a summary of all files created.

For background on how this command relates to `/create-learning-path`, refer to `.cursor/learning-path-workflows/workflows.md`.

---

## Critical rules

1. **Never modify the website repo.** The `website` repo is a read-only source. Read the learning path markdown, frontmatter, and canonical docs from it, but never add `pathfinder_data`, insert the `{{< pathfinder/json >}}` shortcode, or otherwise write to it. All generated files live in the interactive-tutorials repo.
2. **Read all canonical feature docs before writing content.** Identify every Grafana product/feature referenced in the milestones. Read the docs pages in full from the local `website` repo first, then WebFetch. These docs are the authoritative source for all factual claims — never rely on training data.
3. **Scaffold ALL milestones.** Every milestone needs a `content.json`, including conceptual, intro, and conclusion pages. Pathfinder tracks progress through every milestone.
4. **Capture all content in `content.json`.** Since the website no longer renders this learning path, every milestone's conceptual prose must be carried into its `content.json` as markdown blocks. Nothing should remain only in the website markdown. Gate any carried-over screenshot, video, or markdown image per [Screenshots and videos](../../docs/learning-path-authoring.md#screenshots-and-videos-website-only-in-pathfinder) — don't leave it ungated just because it came from the website source. Don't gate plain YouTube text links or `website.yaml` `cta.image`.
5. **`business-value` is markdown/media-only.** Never add interactive, section, guided, or multistep blocks to the `business-value` milestone — including inside a `conditional`'s `whenTrue`/`whenFalse`. Every block there, at any depth, must be `markdown`, `image`, or `video`. This covers both existing gating shapes: the dedicated wrap (`whenTrue: [{"type": "image"}]`, `whenFalse: []`, e.g. `visualization-metrics-lj`) and the dual-branch markdown form (`whenTrue`/`whenFalse` both `markdown`, e.g. `visualization-logs-lp`) — see Rule 4 for gating screenshots/videos.
6. **Exclude `business-value` from the path manifest.** Do not include the `business-value` milestone in the path-level `manifest.json` `milestones` array. It has its own `manifest.json` with `depends: []` and `recommends: ["[slug]-[first-interactive-milestone]"]`, but it is not a path stop. The path's `milestones` array starts with the first interactive milestone.
7. **Include supplementary content from frontmatter, except `side_journeys`.** Extract `related_journeys` and `cta.troubleshooting` from each `index.md` and add them as markdown blocks at the end of the `blocks` array. Don't carry over `side_journeys` ("More to explore (optional)") in either `content.json` or `website.yaml`: a guide is often opened on its own from a Learn journey, a recommendation, or search, where "At this point in your journey" is untrue.
8. **Derive `website.yaml` from existing front matter.** Create a `website.yaml` for the path and every milestone that captures the existing markdown front matter (`menuTitle`, `description`, `weight`, `step`, `cta`, `related_journeys`). Don't invent metadata — take values from the source front matter or docs, and where a required field is missing from the source, ask the user. Refer to `docs/website-yaml-reference.md`.
9. **Use Playwright for selectors.** Never guess. Always inspect the actual DOM at `learn.grafana.net`.
10. **User handles all Pathfinder testing.** Tell the user which `content.json` to import into the Block Editor. Wait for their feedback. Never import JSON or click interactive buttons yourself.
11. **Ask before fixing.** When the user reports a broken selector, explain the problem and proposed fix, then wait for approval.
12. **3-attempt limit per selector.** If a selector fails after 3 tries, mark it `TODO:manual-review` and move on.
13. **Update CODEOWNERS.** Add the new `[slug]-lj/` directory to `.github/CODEOWNERS`.

---

## Path ending rules

Legacy website paths assume the learner reads every milestone in order from the cover. In Pathfinder, a guide is often opened on its own, so drop or rewrite template text that is only true in order:

- **No next-milestone teaser.** Don't write "In the next milestone, you'll …", and remove it when it appears in the source prose. Pathfinder's completion panel already names the next milestone when there is one. If the teaser shares a markdown block with other prose, remove only the teaser sentence.
- **Don't name the set of guides.** In text a learner sees, don't call a learning path a "path", "learning path", "milestone", or "journey". Use its title ("Congratulations on completing Monitor a Linux server!"), or "these guides" where the title is already on screen ("In these guides, you:"). "Journey" means a Grafana Learn journey: keep it for links to `/docs/learning-hub/` and for other senses such as "critical user journeys".
- **Cover template blocks.** Don't carry over the cover's "## More to explore" block ("We'll provide you opportunities where it makes sense."). Keep a "## Troubleshooting" block only when at least one guide in the path has a `hint` field.

---

## Anti-patterns

- In `content.json` blocks, use `content` for instruction text — not `description`. The `description` field belongs in `website.yaml` (see `docs/website-yaml-reference.md`)
- Never use `formvalue` — use `targetvalue`
- Include `exists-reftarget` in requirements for steps with a `reftarget` (repo convention)
- Never use position-based selectors (`:nth-child`, `:first-of-type`)
- Never use non-standard CSS (`:contains()`, `:has-text()`)
- Never use data-dependent selectors — use `^=` starts-with patterns
- Never leave placeholder selectors (`"[selector]"`, `"TODO"`)
- Never leave a screenshot, video, or markdown image ungated in `content.json` — wrap it in a `conditional` with `conditions: ["renderer:website"]` (see Step 3)

---

## Reference

Consult these during the workflow:

| Document | When |
| --- | --- |
| `build-interactive-lj/reference/json-schema.md` | Writing content.json (block types, action types, field reference) |
| `build-interactive-lj/reference/selector-patterns.md` | Discovering selectors (priority, stability, anti-patterns) |
| `create-learning-path/reference/frontmatter-schema.md` | Reading website front matter fields and CTA types (source only) |
| `docs/website-yaml-reference.md` | Creating website.yaml (field reference, CTA types, examples) |
| `docs/manifest-reference.md` | Generating manifest.json files |
| `docs/learning-path-authoring.md` | Gating screenshots/videos for website-only rendering |
| `.cursor/proven-patterns.mdc` | Reusable patterns for common Grafana UI elements (auto-loaded) |

---

## Quick reference

### Block types

`markdown` · `interactive` · `multistep` · `section` · `guided` · `conditional`

### Action types

`highlight` · `button` · `formfill` · `hover` · `navigate` · `noop` · `popout`

### Selector priority

`data-testid` > `aria-label` > `href` > `id` > stable class

### Key properties

- `doIt: false` — hides "Do it" button, keeps "Show me"
- `targetvalue` — text to enter for `formfill` actions
- `content` — instruction text for interactive blocks
