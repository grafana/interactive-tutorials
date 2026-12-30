# Metadata reference for `website.yaml`

Each learning path directory (`<NAME>-lj/`) and each of its step subdirectories contains a `website.yaml` file.
This file carries metadata consumed by the `grafana/website` build.
For learning paths, `manifest.json` controls in-product recommendation targeting. Standalone guide catalog entries also use fields from `manifest.json` and `content.json`.

For standalone guides, see [Standalone guide catalog](#standalone-guide-catalog).

Learning paths use two kinds of `website.yaml`:

- **Path-level**: `<NAME>-lj/website.yaml`. Describes the whole learning path.
- **Step-level**: `<NAME>-lj/<STEP>/website.yaml`. Describes a single step in the path.

## Path-level fields

### Required

| Field                     | Type   | Notes                                                                                                                                                                  |
| ------------------------- | ------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `menuTitle`               | string | Short title. Read by breadcrumb, card, path-card, and learning-hub partials.                                                                                           |
| `weight`                  | int    | Hugo page weight. Read explicitly by the content adapter and used as the sort key in `layouts/partials/learning-hub/journey-row.html` (`sort .Pages "Params.weight"`). |
| `step`                    | int    | Always `1` at the path level. `single-journey-main.html` uses `eq .Params.step 1` to render the start CTA and skip pagination.                                         |
| `journey.group`           | string | One of `onboarding`, `data-availability`, `query-and-visualize`, `take-action`. Used by `layouts/learning-hub/home.html` for grouping and filtering.                   |
| `journey.skill`           | string | `Beginner` or `Intermediate`. Rendered on card / card-small / path-card. Defaults to `TBD` if missing.                                                                 |
| `journey.source`          | string | Free-text provenance label. Rendered as-is on the card. Defaults to `TBD` if missing. Convention: `Docs & blog posts`.                                                 |
| `journey.logo.src`        | string | Path to the path icon under `/static/img/menu/`. Read by card and card-small.                                                                                          |
| `journey.logo.background` | string | CSS color for the icon background.                                                                                                                                     |
| `journey.logo.width`      | int    | Icon width in pixels.                                                                                                                                                  |
| `journey.logo.height`     | int    | Icon height in pixels.                                                                                                                                                 |
| `cta.type`                | string | Always `start` at the path level. Selects the `start.html` partial in `single-journey-main.html`.                                                                      |
| `cta.title`               | string | Heading shown on the start CTA. Read by `start.html`.                                                                                                                  |
| `cta.cta_text`            | string | Button label on the start CTA. Read by `start.html`.                                                                                                                   |
| `description`             | string | One-sentence summary. Read explicitly by the content adapter and passed to Hugo as the page description (meta tags, listings).                                         |

### Optional

| Field                            | Type   | Notes                                                                                                                            |
| -------------------------------- | ------ | -------------------------------------------------------------------------------------------------------------------------------- |
| `show_play`                      | bool   | Set to `false` to hide the play button. Defaults to shown when omitted. Read by `single-journey-main.html` and `path-card.html`. |
| `show_cloud`                     | bool   | Set to `false` on a path that only works on Grafana Play, so the page doesn't offer **Open in Grafana Cloud**. Defaults to shown when omitted. The website must read this field on the path page, the path card, and the `learning-path` shortcode. |
| `related_journeys.title`         | string | Heading for the related block. Use `Related guides` when the items are learning paths. Rendered by `related-journeys.html`.                        |
| `related_journeys.heading`       | string | Lead-in sentence above the list.                                                                                                 |
| `related_journeys.items[].title` | string | Display title of the related path.                                                                                               |
| `related_journeys.items[].link`  | string | URL or site-relative path to the related path.                                                                                   |

### Not consumed (candidates for removal)

These fields appear in current `website.yaml` files but are not read by any template under [PR-31372](https://github.com/grafana/website/pull/31372):

| Field            | Notes                                                                                                                                                                                          |
| ---------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `keywords`       | No template under `/docs/learning-paths/` reads `.Params.keywords`. Not surfaced as meta keywords by the docs layout.                                                                          |
| `cascade.layout` | The content adapter does not implement Hugo's `cascade` mechanism, and each step's `website.yaml` already sets its own `layout: single-journey`. Merged into `.Params.cascade` but never read. |

## Step-level fields

### Required

| Field         | Type   | Notes                                                                                                                                                 |
| ------------- | ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| `menuTitle`   | string | Step title in the path sidebar. Read by breadcrumb, `nav.html`, and `pagination.html` via the `menuTitle` partial.                                    |
| `step`        | int    | 1-based step number. The path itself is `1`, so the first content step is typically `2`. Drives `single-journey` pagination, sidebar, and CTA gating. |
| `layout`      | string | Always `single-journey`. `layouts/docs/single.html` dispatches on it.                                                                                 |
| `cta.type`    | string | See [CTA types](#cta-types). `continue` is the default branch (no extra partial); `success` and `conclusion` select dedicated partials.               |
| `description` | string | One-sentence summary. Read explicitly by the content adapter and passed to Hugo as the page description.                                              |

### Optional

| Field                               | Type   | Notes                                                                                                                                       |
| ----------------------------------- | ------ | ------------------------------------------------------------------------------------------------------------------------------------------- |
| `cta.image.src`                     | string | Optional banner image rendered above the step body by `single-journey-main.html`.                                                           |
| `cta.image.width`                   | int    | Image width in pixels.                                                                                                                      |
| `cta.image.height`                  | int    | Image height in pixels.                                                                                                                     |
| `cta.troubleshooting.title`         | string | Heading for the troubleshooting block shown after a `success` CTA when the user clicks the "not successful" option. Read by `success.html`. |
| `cta.troubleshooting.items[].title` | string | Display title of a troubleshooting link.                                                                                                    |
| `cta.troubleshooting.items[].link`  | string | URL of a troubleshooting link.                                                                                                              |
| `related_journeys`                  | object | Final step (`end-journey/`) only: paths to take next, as metadata. The website doesn't render this block on a page rendered from `content.json`, so put visible links in a `content.json` markdown block. Same fields as the [path-level](#path-level-fields) `related_journeys`.                 |

### Rendered but no longer written

| Field           | Notes |
| --------------- | ----- |
| `side_journeys` | The step-level "More to explore (optional)" block (`title`, `heading`, `items[].title`, `items[].link`, `items[].anchor`), rendered by `side-journeys.html` when present. Don't add it to new or converted packages: a guide is often opened on its own, where its "At this point in your journey" lead-in is untrue. Existing occurrences are being removed ([#838](https://github.com/grafana/interactive-tutorials/issues/838)). |

### Not used by the website and to-be-removed

| Field      | Notes                                                                                                                                                                                           |
| ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `weight`   | The content adapter assigns it as Hugo's page weight, but step navigation is filtered by `Params.step` in `pagination.html` and `nav.html`. No template iterates step children in weight order. |
| `layout`   | The content adapter sets `layout: single-journey` itself and overrides any value in `website.yaml`.                                                                                             |
| `keywords` | No template under `/docs/learning-paths/` reads `.Params.keywords` on step pages.                                                                                                               |

## CTA types

`cta.type` controls the button rendered at the bottom of the page.

| Value        | Used at                                | Meaning                                                           |
| ------------ | -------------------------------------- | ----------------------------------------------------------------- |
| `start`      | Path-level only.                       | Renders the "start the path" entry button.                        |
| `continue`   | Intermediate step.                     | Advances to the next step.                                        |
| `success`    | Intermediate step.                     | Marks a step as a verified checkpoint. Advances to the next step. |
| `conclusion` | Final step (typically `end-journey/`). | Closes the path.                                                  |

## Sourcing global defaults

The `success` and `conclusion` CTA partials do not read their copy from per-path `website.yaml`.
They read from `.CurrentSection.Parent.Params.cta.defaults.success` and `.Params.conclusion`, which live on the website repo's `content/docs/learning-paths/_index.md`.
This applies site-wide and is not configurable per path.

## Relationship to `manifest.json`

For learning paths, the website reads metadata from `website.yaml`.
`manifest.json` controls in-product recommendation targeting and is not consumed by the website build.

### Possible future consolidation

The path-level `manifest.json` carries a `milestones` array that defines the canonical step order for the in-product PathFinder.
The website's `step:` (and `weight:`) fields duplicate this ordering.

The website also renders intro pages (`business-value`, `value-*`, `advantages-*`) that are deliberately excluded from `milestones`, so the two orderings aren't currently exactly the same.

A later change could have the content adapter derive step order from `manifest.milestones` and drop `step:` from step-level `website.yaml`.
That would require:

- Syncing `manifest.json` into `data/docs/interactive-learning/` alongside `content.json` and `website.yaml`.
- Deciding how website-only intro pages are represented (prelude list, manifest "context" milestone type, or directory convention).
- Reconciling any divergences between `step:` order and `milestones` order.

## Conventions

- The final step directory is conventionally named `end-journey/` (some paths use `end-<topic>/`).
  Its `cta.type` is `conclusion`.
- `related_journeys` lives at the path level and, optionally, on the final step (`end-journey/`), where it suggests paths to take next.
  On the final step it is metadata only: when the page renders from `content.json`, the website skips it, so the visible "Related guides" links must also be a markdown block in that step's `content.json`.
  Where its items are learning paths, use the `title` "Related guides" and a `heading` that doesn't call the set a "path", "learning path", or "journey".
  Keep "journey" when an item links to a Grafana Learn journey (`/docs/learning-hub/`).
- Don't add `side_journeys` to steps (see [Rendered but no longer written](#rendered-but-no-longer-written)).
- Path-level `weight` values are spaced (for example, 100, 200, 300) so paths can be reordered without renumbering.
- `description` should be a single sentence and avoid duplicating `menuTitle`.

## Minimal examples

Path-level, only the fields consumed by PR-31372:

```yaml
menuTitle: Monitor IIS web servers
weight: 255
step: 1
journey:
  group: data-availability
  skill: Beginner
  source: Docs & blog posts
  logo:
    src: /static/img/menu/grafana2.svg
    background: "#FFFFFF"
    width: 80
    height: 80
cta:
  type: start
  title: Are you ready?
  cta_text: Let's go!
description: Set up the IIS integration to monitor request rates, error rates, and worker process health.
```

Step-level, only the fields consumed by PR-31372:

```yaml
menuTitle: Configure IIS integration
step: 6
cta:
  type: success
description: Learn how to configure Grafana Alloy to collect IIS request rates, error codes, and worker process metrics.
```

## Standalone guide catalog

To list a standalone guide in the Marketplace, add a `website.yaml` file with a public `catalog` entry beside its `manifest.json` and `content.json`. Add a separate public entry for each nested standalone guide you want to list. The [version 1 schema](schemas/website-catalog-v1.json) defines the fields for public and internal entries.

A standalone guide without `website.yaml` stays off the Marketplace and doesn't fail CI for missing catalog metadata. If you add the file, CI validates it.

### Fill out a public entry

Start with this example from the [Explore guide](../get-started-see-explore/website.yaml). Replace the values with your guide’s details. For a guide that opens on the reader’s own stack, see the [RSS dashboard example](../first-dashboard-rss/website.yaml).

```yaml
catalog:
  schemaVersion: 1 # Keep this at 1.
  visibility: public # public or internal. For internal, use the short entry below.
  id: get-started-see-explore # Copy the exact ID from content.json.
  title: Use Explore to query data without building a dashboard # Use the title from content.json unless the listing needs different wording.
  summary: Open Explore on Grafana Play, see where the data source picker lives, and run a query that comes back as a chart. # Start with description from manifest.json.
  topic: onboarding # Use category from manifest.json.
  author: grafana # grafana or community
  products:
    - grafana-cloud
    - grafana
  level: Beginner # Beginner, Intermediate, or Advanced
  outcomes:
    - Open Explore on Grafana Play, see where the data source picker lives, and run a query that comes back as a chart.
  launch:
    target: play # stack or play
    path: /explore # Copy startingLocation from manifest.json for play. Omit for stack.
  sections: # Preview what readers will learn in each section, in guide order.
    - id: open-explore
      heading: Open Explore
      outcome: Learn how to find Explore for ad hoc data queries.
    - id: answer-the-question
      heading: Answer the question
      outcome: Learn how to use Explore to answer a question without building a dashboard.
```

1. **Identify the guide**

   - `id` — Use the exact `id` from both `content.json` and `manifest.json`.
   - `title` — Start with the `title` from `content.json` and adjust if needed.
   - `summary` — Start with the one-sentence `description` from `manifest.json` and adjust if needed.
   - `topic` — Start with the `category` from `manifest.json`.

2. **Describe the audience and scope**

   - `author` — The schema accepts `grafana` or `community`. For now, set all guides to `grafana`.
   - `products` — List the product IDs the guide covers in display order.
   - `level` — Choose `Beginner`, `Intermediate`, or `Advanced`. This field is required. Enter `Beginner` if no level has been chosen.

3. **Describe what readers will do**

   - `outcomes` — List one or more skills readers will gain from the whole guide.
   - `sections` — Copy every section’s ID and title from `content.json` in reading order, using the title as `heading`. Include sections inside conditional blocks, listing the true branch before the false branch. Describe when each branch applies. Write one concrete `outcome` per section (240 characters maximum). Keep IDs stable when you rename sections.

     Make catalog edits in `website.yaml`. Two older guides use a section ID only in the catalog. Pathfinder saves progress by the section’s position in `content.json` for these guides. Keep the section in place, leave its ID out of the guide, and match its title exactly in the preview.

     | Guide | Section position | Preview ID |
     | --- | --- | --- |
     | `find-and-investigate-your-first-insight-ml8n` | `blocks[2]` | `navigate-to-the-entity-catalog` |
     | `show-hide-rules-1l2h` | `blocks[1]` | `steps` |

4. **Choose where the guide opens**

   - `launch.target` — Use `stack` for a reader’s own stack and omit `launch.path`. This requires targeting without a host restriction. Use `play` for Grafana Play. Every targeting alternative in the manifest must then require `play.grafana.org`. Use the existing hostname spelling or the exact regex `^play\.grafana\.org$`. A catch-all source (`.*`) allows any host. Other host restrictions cannot establish a stack launch.
   - `launch.path` — Set this only when `launch.target` is `play`. Copy `startingLocation` from `manifest.json` exactly. Version 1 accepts `/` or a path starting with a single slash and containing only ASCII letters, digits, hyphens, underscores, and slashes. Periods, query strings, and fragments are unsupported.

5. **Add optional details when useful**

   - `keywords` — List search terms for the guide.
   - `sourceDocs` — List HTTPS URLs with a slash after the host (for example, `https://grafana.com/`) or site-relative paths beginning with `/docs/`.
   - `related` — Use IDs of standalone guides with public Marketplace entries. List related guides in the order readers should see them, for example `[{id: explore-getting-started}]`.

The website repo handles colors, featured placement, and reading-time estimates.

### Keep a guide internal

To explicitly mark a standalone guide as internal, use this complete entry. You can also omit `website.yaml` to keep the guide off the Marketplace.

```yaml
catalog:
  schemaVersion: 1
  visibility: internal
```

### Check your changes

If the guide has a public catalog entry, update `website.yaml` in the same PR when you change the guide’s sections, launch destination, or learning outcomes. From the repository root, with PyYAML and jsonschema installed, run:

```sh
python3 scripts/validate-website-catalog.py
```

Fix errors such as mismatched IDs, out-of-order sections, or a launch target that conflicts with the manifest. The PR check reports new or changed differences against the base revision and shows both values. Review warnings about differences in the title, summary, topic, or section headings and reconcile the copy when appropriate.
