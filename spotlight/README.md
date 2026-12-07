# Page spotlights

Create one JSON file per team in this folder. Each file contains an array.
List standalone interactive
guide or learning path package IDs in sidebar order. A page can belong to one
spotlight across all files. A trailing slash is optional.

For example, a team file could contain the following when ready to publish.

```json
[
  {
    "path": "/alerting/list",
    "heading": "Get started with alerting",
    "guides": ["alerting-101", "deploy-alert-terraform-lj"]
  }
]
```

Use `additionalPaths` for other exact Grafana pages and an optional `schedule`
with inclusive UTC `startDate` and/or `endDate` in YYYY-MM-DD format. Removing
an object retires it after CDN publication and the next recommender reload.

Set `"popOut": true` to open the sidebar automatically the first time a user
lands on one of the spotlight's pages. It is off by default and each browser
sees it once. To show it again, for example after changing the guides, add or
increase `popOutVersion`:

```json
{ "popOut": true, "popOutVersion": 2 }
```

Add `popOutCohorts` to open the sidebar only for users in at least one of the
listed cohorts. Everyone still sees the spotlight guides once they open the
sidebar themselves.

```json
{ "popOut": true, "popOutCohorts": ["new-user"] }
```

PR validation checks package IDs and page ownership. The deploy job combines
the reviewed files into `packages/spotlights.json` beside `repository.json`.
Only the aggregate is published. See the [spotlight reference](../docs/spotlight-reference.md) for ownership, validation and the CDN contract.
