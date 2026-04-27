# Widget Pattern Reference

These patterns are extracted from a validated, production Datadog dashboard. Every structure
shown here has been confirmed to import and render correctly.

## Table of Contents
1. [query_value — Single Number KPI](#query_value)
2. [query_value — With Formula](#query_value-formula)
3. [timeseries — Simple Line Chart](#timeseries-simple)
4. [timeseries — Multi-Query with Formulas](#timeseries-multi)
5. [timeseries — Percentage Calculation](#timeseries-percentage)
6. [timeseries — With group_by](#timeseries-groupby)
7. [toplist — By Count](#toplist-count)
8. [toplist — By Metric with Formula](#toplist-metric)
9. [group — Collapsible Section](#group)

---

## query_value — Single Number KPI {#query_value}

Use for headline numbers: total requests, error counts, download counts.

```json
{
  "definition": {
    "title": "Total Requests",
    "type": "query_value",
    "requests": [
      {
        "queries": [
          {
            "data_source": "logs",
            "name": "a",
            "search": {
              "query": "source:cloudflare @ClientRequestHost:example.com"
            },
            "indexes": ["*"],
            "compute": {
              "aggregation": "count"
            }
          }
        ],
        "response_format": "scalar"
      }
    ],
    "autoscale": true
  }
}
```

**Notes:**
- `autoscale: true` lets Datadog pick the right unit (K, M, B).
- No `formulas` array needed when you just want the raw count.
- Do NOT add `conditional_formats` — it breaks the widget.

---

## query_value — With Formula {#query_value-formula}

Use when you need to transform the value (e.g., bytes → GB).

```json
{
  "definition": {
    "title": "Total Bandwidth (GB)",
    "type": "query_value",
    "requests": [
      {
        "queries": [
          {
            "data_source": "logs",
            "name": "a",
            "search": {
              "query": "source:cloudflare @ClientRequestHost:example.com"
            },
            "indexes": ["*"],
            "compute": {
              "aggregation": "sum",
              "metric": "@EdgeResponseBodyBytes"
            }
          }
        ],
        "response_format": "scalar",
        "formulas": [
          {
            "formula": "a / 1073741824"
          }
        ]
      }
    ],
    "autoscale": true,
    "precision": 2
  }
}
```

**Notes:**
- `precision` controls decimal places. Use `1` for latency, `2` for GB.
- 1073741824 = 1024^3 (bytes to GB).
- The `compute.metric` field specifies which log field to aggregate.

---

## timeseries — Simple Line Chart {#timeseries-simple}

Use for single-metric time series like requests over time.

```json
{
  "definition": {
    "title": "Requests Over Time",
    "show_legend": true,
    "legend_layout": "vertical",
    "type": "timeseries",
    "requests": [
      {
        "queries": [
          {
            "data_source": "logs",
            "name": "requests",
            "search": {
              "query": "source:cloudflare @ClientRequestHost:example.com"
            },
            "indexes": ["*"],
            "compute": {
              "aggregation": "count"
            },
            "group_by": []
          }
        ],
        "response_format": "timeseries",
        "formulas": [
          {
            "alias": "Requests",
            "formula": "requests"
          }
        ],
        "display_type": "line"
      }
    ]
  }
}
```

**Notes:**
- `group_by: []` is explicit and required, don't omit it.
- `response_format` must be `"timeseries"`, not `"scalar"`.
- `display_type` can be `"line"`, `"bars"`, or `"area"`.
- `alias` in formulas controls the legend label.

---

## timeseries — Multi-Query with Formulas {#timeseries-multi}

Use when comparing multiple series (e.g., downloads by compute platform).

```json
{
  "definition": {
    "title": "Downloads by Compute Platform",
    "show_legend": true,
    "legend_layout": "vertical",
    "type": "timeseries",
    "requests": [
      {
        "queries": [
          {
            "data_source": "logs",
            "name": "cuda",
            "search": {
              "query": "source:cloudflare @ClientRequestHost:example.com @ClientRequestPath:*whl\\/cu*"
            },
            "indexes": ["*"],
            "compute": { "aggregation": "count" },
            "group_by": []
          },
          {
            "data_source": "logs",
            "name": "cpu",
            "search": {
              "query": "source:cloudflare @ClientRequestHost:example.com @ClientRequestPath:*whl\\/cpu*"
            },
            "indexes": ["*"],
            "compute": { "aggregation": "count" },
            "group_by": []
          },
          {
            "data_source": "logs",
            "name": "rocm",
            "search": {
              "query": "source:cloudflare @ClientRequestHost:example.com @ClientRequestPath:*whl\\/rocm*"
            },
            "indexes": ["*"],
            "compute": { "aggregation": "count" },
            "group_by": []
          }
        ],
        "response_format": "timeseries",
        "formulas": [
          { "alias": "CUDA", "formula": "cuda" },
          { "alias": "CPU", "formula": "cpu" },
          { "alias": "ROCm", "formula": "rocm" }
        ],
        "display_type": "line"
      }
    ]
  }
}
```

**Notes:**
- All queries go in a single `queries` array inside one `requests` entry.
- Each query gets a unique `name` that the formulas reference.
- Each formula gets an `alias` for the legend.
- Escape forward slashes in path patterns: `\\/` not `/`.

---

## timeseries — Percentage Calculation {#timeseries-percentage}

Use for rates like error rate or cache hit rate as a percentage.

```json
{
  "definition": {
    "title": "Error Rate (%)",
    "show_legend": true,
    "legend_layout": "vertical",
    "legend_columns": ["avg", "min", "max", "value", "sum"],
    "type": "timeseries",
    "requests": [
      {
        "queries": [
          {
            "data_source": "logs",
            "name": "errors5xx",
            "search": {
              "query": "source:cloudflare @ClientRequestHost:example.com @EdgeResponseStatus:[500 TO 599]"
            },
            "indexes": ["*"],
            "compute": { "aggregation": "count" },
            "group_by": []
          },
          {
            "data_source": "logs",
            "name": "total",
            "search": {
              "query": "source:cloudflare @ClientRequestHost:example.com"
            },
            "indexes": ["*"],
            "compute": { "aggregation": "count" },
            "group_by": []
          }
        ],
        "response_format": "timeseries",
        "formulas": [
          { "alias": "5xx Errors", "formula": "errors5xx" },
          { "alias": "Total Requests", "formula": "total" },
          { "alias": "Error Rate %", "formula": "(errors5xx / total) * 100" }
        ],
        "style": {
          "palette": "dog_classic",
          "line_type": "solid",
          "line_width": "normal"
        },
        "display_type": "line"
      }
    ]
  }
}
```

**Notes:**
- Define numerator and denominator as separate named queries.
- The percentage formula references both: `(errors5xx / total) * 100`.
- Including the raw counts alongside the percentage is useful for context.
- `legend_columns` controls which stats appear in the legend tooltip.
- `style` is optional but controls line appearance.

---

## timeseries — With group_by {#timeseries-groupby}

Use when you want Datadog to automatically break down by a facet (e.g., status code, country).

```json
{
  "definition": {
    "title": "Requests by Status Code",
    "show_legend": true,
    "legend_layout": "vertical",
    "type": "timeseries",
    "requests": [
      {
        "queries": [
          {
            "data_source": "logs",
            "name": "a",
            "search": {
              "query": "source:cloudflare @ClientRequestHost:example.com"
            },
            "indexes": ["*"],
            "compute": { "aggregation": "count" },
            "group_by": [
              {
                "facet": "@EdgeResponseStatus",
                "limit": 10,
                "sort": {
                  "aggregation": "count",
                  "order": "desc"
                }
              }
            ]
          }
        ],
        "response_format": "timeseries",
        "formulas": [
          { "formula": "a" }
        ],
        "display_type": "line"
      }
    ]
  }
}
```

**Notes:**
- `group_by` replaces manual multi-query patterns when you want automatic facet breakdown.
- `limit` controls how many groups to show (top N).
- `sort` inside group_by controls which groups appear (most frequent, highest bandwidth, etc.).
- When using group_by, you typically only need one query and one formula.

---

## toplist — By Count {#toplist-count}

Use for "Top N" ranked lists by request count.

```json
{
  "definition": {
    "title": "Top Paths by Requests",
    "type": "toplist",
    "requests": [
      {
        "queries": [
          {
            "data_source": "logs",
            "name": "a",
            "search": {
              "query": "source:cloudflare @ClientRequestHost:example.com"
            },
            "indexes": ["*"],
            "compute": { "aggregation": "count" },
            "group_by": [
              {
                "facet": "@ClientRequestPath",
                "limit": 25,
                "sort": {
                  "aggregation": "count",
                  "order": "desc"
                }
              }
            ]
          }
        ],
        "response_format": "scalar",
        "formulas": [
          { "formula": "a" }
        ],
        "sort": {
          "count": 25,
          "order_by": [
            { "type": "formula", "index": 0, "order": "desc" }
          ]
        }
      }
    ],
    "style": {}
  }
}
```

**Notes:**
- `response_format` is `"scalar"` for toplists, NOT `"timeseries"`.
- The `sort` block goes inside the request object, not the definition.
- `sort.count` should match `group_by.limit`.
- `sort.order_by[].index` refers to the formula index (0-based).
- `"style": {}` at the definition level is fine — Datadog uses defaults.

---

## toplist — By Metric with Formula {#toplist-metric}

Use for ranked lists by a computed metric (e.g., bandwidth in GB).

```json
{
  "definition": {
    "title": "Top Paths by Bandwidth (GB)",
    "type": "toplist",
    "requests": [
      {
        "queries": [
          {
            "data_source": "logs",
            "name": "a",
            "search": {
              "query": "source:cloudflare @ClientRequestHost:example.com"
            },
            "indexes": ["*"],
            "compute": {
              "aggregation": "sum",
              "metric": "@EdgeResponseBodyBytes"
            },
            "group_by": [
              {
                "facet": "@ClientRequestPath",
                "limit": 25,
                "sort": {
                  "aggregation": "sum",
                  "metric": "@EdgeResponseBodyBytes",
                  "order": "desc"
                }
              }
            ]
          }
        ],
        "response_format": "scalar",
        "formulas": [
          { "formula": "a / 1073741824" }
        ],
        "sort": {
          "count": 25,
          "order_by": [
            { "type": "formula", "index": 0, "order": "desc" }
          ]
        }
      }
    ],
    "style": {}
  }
}
```

**Notes:**
- When sorting by a metric (not count), the `group_by.sort` must include both `aggregation` and `metric`.
- The formula transforms the display (bytes → GB) but the sort still uses the raw metric.

---

## group — Collapsible Section {#group}

Use to organize related widgets into a named, collapsible section. Works in `ordered` layout dashboards only.

```json
{
  "definition": {
    "title": "CUDA Platform",
    "type": "group",
    "layout_type": "ordered",
    "widgets": [
      {
        "definition": {
          "title": "CUDA Total Downloads",
          "type": "query_value",
          "requests": [
            {
              "queries": [
                {
                  "data_source": "logs",
                  "name": "a",
                  "search": {
                    "query": "source:cloudflare @ClientRequestHost:example.com @ClientRequestPath:*whl\\/cu*.whl NOT @ClientRequestPath:*.whl.metadata"
                  },
                  "indexes": ["*"],
                  "compute": { "aggregation": "count" }
                }
              ],
              "response_format": "scalar",
              "formulas": [{ "formula": "a" }]
            }
          ],
          "autoscale": true
        }
      }
    ]
  }
}
```

**Notes:**
- `group` widgets have their own `layout_type: "ordered"` and a nested `widgets` array.
- Any widget type can go inside a group — `query_value`, `timeseries`, `toplist`, even other groups.
- Groups are collapsible in the Datadog UI, making them ideal for per-platform or per-service breakdowns where some sections (e.g., low-volume platforms like ROCm or XPU) can be folded away.
- Query names inside group widgets follow the same rules as top-level widgets: alphanumeric + underscores only, no parentheses or special characters.
