---
name: datadog-dashboard-builder
description: >
  Build importable Datadog dashboard JSON files from scratch or modify existing ones.
  Use this skill whenever the user asks to create a Datadog dashboard, build monitoring
  widgets, generate dashboard JSON, or import a dashboard into Datadog — regardless of
  data source. Trigger for any combination of Datadog with: APM, traces, spans,
  service latency, error rate, throughput, custom metrics, infrastructure metrics,
  host monitoring, container monitoring, Kubernetes, CPU/memory/disk, logs, log analytics,
  Cloudflare, CDN, R2, timeseries, toplist, query_value, SLO, or observability.
  Also trigger when the user describes a monitoring scenario ("I want to track p99 latency
  for my API", "show me error rates by service", "build a dashboard for my infra") even
  if they don't say "Datadog" or "JSON" explicitly. If the user has a broken dashboard
  JSON that won't import, this skill can diagnose and fix it.
---

# Datadog Dashboard JSON Builder

This skill produces dashboard JSON that imports cleanly into Datadog on the first try via
**Dashboards → New Dashboard → Import Dashboard JSON** (or the API). The JSON format
has many undocumented quirks — this skill encodes the patterns that actually work.

## Workflow

1. Ask the user what they want to monitor (service, data source, key metrics).
2. Identify the data source(s) involved — see the **Data Sources** section below.
3. Read `references/widget-patterns.md` for validated widget structures.
4. Read the relevant reference file for your data source:
   - **Logs / Cloudflare:** `references/cloudflare-fields.md` for field names and query syntax.
   - **APM / custom metrics / infrastructure:** `references/apm-and-metrics.md` for query structure, metric names, and APM stat fields.
5. For a complete working 47-widget example, see `references/cloudflare-r2-pytorch-dashboard.json`.
6. Build the JSON, save it as a `.json` file, and present it to the user.

## Data Sources

The `data_source` field is the most critical thing to get right. Each source has a different query structure:

| `data_source` | What it queries | Query structure |
|---|---|---|
| `"logs"` | Log Management | `search.query`, `indexes`, `compute`, `group_by` |
| `"metrics"` | Custom & infrastructure metrics | `query` string (DogStatsD/metrics query language) |
| `"apm_resource_stats"` | APM service/operation stats | `env`, `service`, `stat`, optional `operation_name` |
| `"spans"` | Trace span analytics | `search.query`, `indexes`, `compute`, `group_by` (like logs) |
| `"rum"` | Real User Monitoring | `search.query`, `indexes`, `compute`, `group_by` (like logs) |

See `references/apm-and-metrics.md` for APM and metrics query patterns. Log query patterns are in `references/widget-patterns.md`.

## Top-Level Structure

Every dashboard JSON must follow this exact shape:

```json
{
  "title": "Dashboard Title",
  "description": "Optional description",
  "widgets": [],
  "layout_type": "ordered",
  "reflow_type": "auto",
  "template_variables": [],
  "notify_list": []
}
```

- `layout_type` should be `"ordered"` (the modern default). Avoid `"free"` unless the user specifically needs drag-and-drop positioning.
- `reflow_type` should be `"auto"`.
- Widget IDs are optional on import — Datadog assigns them. You can include them or omit them.

## Critical Rules

These are the things that cause silent import failures or broken widgets:

1. **Do NOT use `conditional_formats`** in `query_value` widgets. Datadog's import silently accepts them but the widget renders incorrectly or fails. Just omit them entirely.

2. **Use the `queries` + `formulas` pattern**, not the legacy `q` string pattern. Every widget request should have a `queries` array (with named queries like `"a"`, `"b"`, etc.) and a `formulas` array that references those names. Even a simple count needs `"formulas": [{"formula": "a"}]` or can omit formulas entirely and let it default.

3. **Every query needs `data_source`**. For log-based dashboards this is `"logs"`, for metrics it's `"metrics"`, for APM it's `"apm_resource_stats"` or `"spans"`. Omitting it causes the widget to silently return no data.

4. **Always include `"indexes": ["*"]`** in `logs` and `spans` queries. Without this, the query may silently scope to a default index that doesn't contain your data. (Metrics and APM resource stats do not use `indexes`.)

5. **`response_format` matters per widget type:**
   - `query_value` → `"scalar"`
   - `timeseries` → `"timeseries"`
   - `toplist` → `"scalar"`

6. **`group_by` must be an empty array `[]` when not grouping**, not omitted. This applies to `logs` and `spans` queries. Metrics queries don't use the `group_by` array — grouping is done inline in the query string with `.by{tag}`.

7. **Toplist `sort` goes inside the request, not the definition.** The sort structure for toplists is:
   ```json
   "sort": {
     "count": 25,
     "order_by": [{"type": "formula", "index": 0, "order": "desc"}]
   }
   ```
   **Never add a `limit` field inside the `sort` object within `group_by`.** The `limit` belongs on the `group_by` object itself. Putting it inside `sort` causes an import validation error.

8. **`legend_layout` valid values are `"auto"`, `"horizontal"`, and `"vertical"` only.** The value `"table"` appears in the Datadog UI but is rejected by the import API with a schema error. Use `"vertical"` to get a clearly toggle-able legend list alongside the chart. Do not set `legend_columns` when using `"vertical"` or any non-table layout — that field is only valid with `"table"` and will cause its own import error.

9. **Query `name` fields must be valid identifiers: lowercase letters, numbers, and underscores only.** No parentheses, spaces, hyphens, or dots. When auto-generating names from display aliases like `"Bandwidth (GB)"`, strip all non-alphanumeric characters first — `"bandwidth_gb"` not `"bandwidth_(gb)"`. An invalid name causes a runtime "Query Error / Invalid Query" on the widget even though the dashboard imports successfully.

10. **`sum` metric aggregation queries are stricter than `count` queries.** Patterns that work fine for counting log events can cause "Invalid Query" runtime errors in widgets using `sum` on a metric field (e.g., `@EdgeResponseBodyBytes`). Two specific traps:
    - **Do not use two `@ClientRequestPath` filters on the same query.** If you need to scope by path and also exclude something, merge them into a single pattern instead of adding a second filter clause.
    - **`NOT @field:value` negation is not supported in `sum` aggregation queries.** It causes a runtime "Invalid Query" error even though import succeeds.

11. **Datadog wildcard matching is not end-anchored.** `@ClientRequestPath:*.whl` can match `.whl.metadata` files because Datadog finds `.whl` anywhere in the path, not just at the end. To exclude metadata files from count-based download queries, add `NOT @ClientRequestPath:*.whl.metadata` explicitly. For bandwidth (`sum`) queries, skip this exclusion (the `NOT` syntax breaks `sum` queries as noted above) — `.whl.metadata` files are a few KB vs hundreds of MB per wheel, so their impact on GB totals is negligible.

12. **Use `group` widgets to create collapsible dashboard sections.** In `ordered` layout dashboards, you can nest widgets inside a group to create a labelled, collapsible section — useful for per-platform, per-service, or per-environment breakdowns. See `references/widget-patterns.md` for the structure.

13. **Public dashboard share links are tied to a specific dashboard ID.** Importing a JSON file always creates a *new* dashboard with a new ID — it does not update an existing one. If you need the existing public URL to keep working after editing the JSON, use the API: `PUT /api/v1/dashboard/{dashboard_id}` with the updated JSON body.

## Widget Patterns

Read `references/widget-patterns.md` for copy-paste-ready templates of each widget type. The widget types you'll use most are:

- **`query_value`** — Single number KPIs (total requests, p99 latency, error count)
- **`timeseries`** — Line/bar charts over time (traffic trends, error rates, CPU usage)
- **`toplist`** — Ranked lists (top endpoints, top services, top hosts by CPU)
- **`group`** — Collapsible sections containing any mix of the above

## Organizing Dashboards

Structure dashboards in this order for readability:
1. **KPI row** — `query_value` widgets across the top showing headline numbers
2. **Overview trends** — timeseries for the primary signals (requests, latency, error rate)
3. **Error analysis** — error rate timeseries, error breakdowns by type/service
4. **Performance** — latency percentiles, throughput, saturation
5. **Domain-specific analytics** — whatever the service cares about (cache performance, APM services, infra hosts, etc.)
6. **Top-N lists** — toplists for endpoints, services, hosts, errors
7. **Supplementary KPIs** — any additional single-number widgets

## Formula Patterns

Common formula patterns that work correctly:

- **Byte to GB conversion:** `a / 1073741824`
- **Percentage of total:** `(errors / total) * 100` (requires two named queries)
- **Simple passthrough:** `a` (when you just want the raw count/sum)
- **Multi-series comparison:** Define multiple named queries and reference each in a separate formula with an alias
- **Milliseconds to seconds:** `a / 1000`

When using formulas for percentages, define the numerator and denominator as separate named queries, then combine them in the formula. This is more reliable than trying to use `filter` within a single query.

## Search Query Syntax (Logs and Spans)

Datadog log/span search queries follow this pattern:
```
source:<integration> @Field:value @AnotherField:pattern
```

Key syntax rules:
- Exact match: `@http.status_code:404`
- Range: `@http.status_code:[500 TO 599]` or `@http.status_code:>=500`
- Wildcard: `@http.url:*/api/v1/*`
- Combine with AND (space-separated): `service:payments @http.status_code:>=500`
- OR for multi-value: `service:(payments OR checkout)`

For Cloudflare-specific field names, see `references/cloudflare-fields.md`.

## Template Variables

For dashboards that should be filterable, add template variables:
```json
"template_variables": [
  {
    "name": "env",
    "prefix": "env",
    "default": "prod"
  },
  {
    "name": "service",
    "prefix": "service",
    "default": "*"
  }
]
```
Then reference as `$env.value` in search queries or metrics query strings (e.g., `avg:trace.web.request.duration{env:$env.value,service:$service.value}`). Template variables work across all data source types.
