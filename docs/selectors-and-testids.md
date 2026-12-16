# Grafana selector examples

Use the [canonical selector reference](https://github.com/grafana/grafana-pathfinder-app/blob/main/docs/developer/interactive-examples/selectors-reference.md) for general authoring guidance.

These tables are candidate selectors for individual Grafana screens. Verify the element, tag, label and unique match in your Grafana version and locale before using an entry. See the [review rules](../AGENTS.md#critical-rules).

## Common Stable Selectors

On Grafana 13.3.1 at `/dashboards`, the Home selector below matched no element in English or Spanish. Check the current navigation before using it. The Connections link was present for a signed-in admin and absent for an anonymous editor in the test instances.

### Navigation Elements

| Component               | Selector                                                          |
|-------------------------|-------------------------------------------------------------------|
| Home                    | `a[data-testid='data-testid Nav menu item'][href='/']`            |
| Dashboards              | `a[data-testid='data-testid Nav menu item'][href='/dashboards']`  |
| Explore                 | `a[data-testid='data-testid Nav menu item'][href='/explore']`     |
| Alerting                | `a[data-testid='data-testid Nav menu item'][href='/alerting']`    |
| Connections             | `a[data-testid='data-testid Nav menu item'][href='/connections']` |
| Admin                   | `a[data-testid='data-testid Nav menu item'][href='/admin']`       |
| Navigation container    | `div[data-testid="data-testid navigation mega-menu"]`             |

### Editor and Panel Building

| Component                   | Selector                                                                |
|-----------------------------|-------------------------------------------------------------------------|
| Query mode toggle (Code)    | `div[data-testid="QueryEditorModeToggle"] label[for^="option-code-radiogroup"]` |
| Visualization picker toggle | `button[data-testid="data-testid toggle-viz-picker"]`                           |
| Panel title input           | `input[data-testid="data-testid Panel editor option pane field input Title"]`   |

### Drilldowns

| Component             | Selector                                                                                       | Notes                   |
|-----------------------|------------------------------------------------------------------------------------------------|-------------------------|
| Metrics drilldown app | `a[data-testid='data-testid Nav menu item'][href='/a/grafana-metricsdrilldown-app/drilldown']` | Opens app entrypoint    |
| Select metric action  | `button[data-testid="select-action_<metric_name>"]`                                            | Replace `<metric_name>` |
| Related metrics tab   | `button[data-testid="data-testid Tab Related metrics"]`                                        | Tab toggle              |
| Related logs tab      | `button[data-testid="data-testid Tab Related logs"]`                                           | Tab toggle              |

### Tabs: `button` vs `a`

Check the rendered tab before choosing a tag.

| Tab type                                   | Has `href`? | Selector tag | Examples                                        |
|--------------------------------------------|-------------|--------------|-------------------------------------------------|
| Panel-editor tabs                          | No          | `button`     | Queries, Transformations, Alert                 |
| Viz picker tabs                            | No          | `button`     | All visualizations, Suggestions                 |
| Drilldown / app tabs                       | No          | `button`     | Breakdown, Related metrics, Slow traces         |
| **Dashboard scenes `TabsLayout` section tabs** | **Yes** | **`a`**      | Contest Overview tabs (Winner, Full Results, …) |

### Data Source Elements

| Component        | Selector                                             |
|------------------|------------------------------------------------------|
| Name input       | `input[id='basic-settings-name']`                    |
| Connection URL   | `input[id='connection-url']`                         |
| Prometheus type  | `a[href='/connections/datasources/prometheus']`      |
