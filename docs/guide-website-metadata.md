# List a standalone guide in the Grafana Marketplace

The Marketplace on the Grafana website uses the `catalog` entry in `website.yaml` to list a guide and show readers what they’ll learn. Only guides with a public entry can appear. When you create a standalone guide with sections, add `website.yaml` beside its `manifest.json` and `content.json`. Each nested standalone guide gets its own entry. Sectionless parent packages can omit the file. For learning paths and their steps, use the [learning path metadata reference](website-yaml-reference.md#path-level-fields).

## Fill out a public entry

Start with this example from the [Explore guide](../get-started-see-explore/website.yaml). Replace the values with your guide’s details.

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
    - Run a query in Explore and read the resulting chart.
  launch:
    target: play # stack or play
    path: /explore # Copy startingLocation from manifest.json for play. Omit for stack.
  sections: # Preview what readers will learn in each section, in guide order.
    - id: open-explore
      heading: Open Explore
      outcome: Find the data source picker in Explore.
    - id: answer-the-question
      heading: Answer the question
      outcome: Use a query result to answer a question about your data.
```

- **Identify the guide.** Copy `id` exactly from both JSON files. Use the `title` from `content.json`. Start with the manifest’s `description` for the one-sentence `summary` and its `category` for `topic`.
- **Describe the audience and scope.** Set `author` to `grafana` or `community`. List the product IDs the guide covers in display order. Choose `Beginner`, `Intermediate`, or `Advanced` for `level`. Use `Beginner` if no level was chosen.
- **Describe what readers can do.** In `outcomes`, list one or more skills readers will gain from the whole guide. Under `sections`, copy every section’s ID and title from `content.json` in reading order, using the title as `heading`. Write one concrete `outcome` per section (240 characters maximum). Keep IDs stable when you rename sections.
- **Choose where the guide opens.** For a reader’s own stack, use `launch: {target: stack}` and omit `path`. This requires targeting without a host restriction. For Grafana Play, every targeting alternative in the manifest must require `play.grafana.org`. Copy `startingLocation` exactly into `launch.path`.
- **Add optional details when useful.** Use `keywords` for search terms, `sourceDocs` for HTTPS links or `/docs/` paths, and `related` for an ordered list of guide IDs such as `[{id: explore-getting-started}]`.

## Keep a guide internal

For a standalone guide that should stay out of the Marketplace, use this complete entry:

```yaml
catalog:
  schemaVersion: 1
  visibility: internal
```

## Check your changes

Update `website.yaml` in the same PR when you change the guide’s sections, launch destination, or learning outcomes. From the repository root, with PyYAML and jsonschema installed, run:

```sh
python3 scripts/validate-website-catalog.py
```

Fix errors such as mismatched IDs, out-of-order sections, or a launch target that conflicts with the manifest. Review warnings about differences in the title, summary, topic, or section headings and reconcile the copy when appropriate.
