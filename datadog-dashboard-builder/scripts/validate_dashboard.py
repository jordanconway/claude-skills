#!/usr/bin/env python3
"""
Validate a Datadog dashboard JSON file for common import issues.

Usage:
    python validate_dashboard.py <path-to-dashboard.json>

Checks for:
- Required top-level keys
- Widget structure correctness
- Known bad field names
- Missing data_source / indexes
- conditional_formats in query_value (breaks rendering)
- Wrong response_format per widget type
- Missing group_by in timeseries queries
"""

import json
import sys
import re

# Known wrong field names → correct field names
FIELD_CORRECTIONS = {
    "@EdgeResponseBytes": "@EdgeResponseBodyBytes",
    "@ResponseBytes": "@EdgeResponseBodyBytes",
    "@CacheStatus": "@CacheCacheStatus",
    "@CfCacheStatus": "@CacheCacheStatus",
    "@StatusCode": "@EdgeResponseStatus",
    "@ResponseStatus": "@EdgeResponseStatus",
    "@RequestPath": "@ClientRequestPath",
    "@URI": "@ClientRequestPath",
    "@Path": "@ClientRequestPath",
    "@Host": "@ClientRequestHost",
    "@Hostname": "@ClientRequestHost",
    "@Country": "@ClientCountry",
    "@GeoCountry": "@ClientCountry",
    "@IP": "@ClientIP",
    "@RemoteAddr": "@ClientIP",
    "@RequestBytes": "@ClientRequestBytes",
    "@TTFB": "@EdgeTimeToFirstByteMs",
    "@EdgeTTFB": "@EdgeTimeToFirstByteMs",
    "@TimeToFirstByte": "@EdgeTimeToFirstByteMs",
    "@OriginLatency": "@OriginResponseTime",
    "@UpstreamTime": "@OriginResponseTime",
    "@ColoCode": "@EdgeColoCode",
    "@EdgeLocation": "@EdgeColoCode",
    "@PoP": "@EdgeColoCode",
    "@UserAgent": "@ClientRequestUserAgent",
    "@UA": "@ClientRequestUserAgent",
}

EXPECTED_RESPONSE_FORMAT = {
    "query_value": "scalar",
    "toplist": "scalar",
    "timeseries": "timeseries",
}


def validate(dashboard: dict) -> list[dict]:
    """Returns a list of {level: 'error'|'warning', message: str, path: str}."""
    issues = []

    def add(level, msg, path=""):
        issues.append({"level": level, "message": msg, "path": path})

    # Top-level checks
    required = ["title", "widgets", "layout_type"]
    for key in required:
        if key not in dashboard:
            add("error", f"Missing required top-level key: {key}")

    if dashboard.get("layout_type") not in ("ordered", "free"):
        add("warning", f"Unusual layout_type: {dashboard.get('layout_type')!r}. Expected 'ordered' or 'free'.")

    widgets = dashboard.get("widgets", [])
    if not widgets:
        add("warning", "Dashboard has no widgets.")

    for i, widget in enumerate(widgets):
        defn = widget.get("definition", {})
        wtype = defn.get("type", "unknown")
        title = defn.get("title", "(untitled)")
        wpath = f"widgets[{i}] ({title})"

        # Check for conditional_formats in query_value
        if wtype == "query_value" and "conditional_formats" in defn:
            add("error", "conditional_formats in query_value widget — this breaks rendering. Remove it.", wpath)

        # Check nested widgets in groups
        nested = defn.get("widgets", [])
        all_widgets = [(wpath, defn)] + [
            (f"{wpath} → group_widgets[{j}] ({gw.get('definition', {}).get('title', '')})", gw.get("definition", {}))
            for j, gw in enumerate(nested)
        ]

        for wp, d in all_widgets:
            wt = d.get("type", "")
            for req in d.get("requests", []):
                # Check response_format
                rf = req.get("response_format")
                expected = EXPECTED_RESPONSE_FORMAT.get(wt)
                if expected and rf and rf != expected:
                    add("warning", f"response_format is '{rf}' but expected '{expected}' for {wt} widget.", wp)

                for q in req.get("queries", []):
                    # Check data_source
                    if "data_source" not in q:
                        add("error", "Query missing 'data_source'. Add '\"data_source\": \"logs\"' for log queries.", wp)

                    # Check indexes
                    if q.get("data_source") == "logs" and "indexes" not in q:
                        add("warning", "Log query missing 'indexes': [\"*\"]. May scope to wrong index.", wp)

                    # Check field names
                    search_q = q.get("search", {}).get("query", "")
                    metric = q.get("compute", {}).get("metric", "")
                    for gb in q.get("group_by", []):
                        facet = gb.get("facet", "")
                        if facet in FIELD_CORRECTIONS:
                            add("error", f"Wrong field name '{facet}' in group_by. Use '{FIELD_CORRECTIONS[facet]}'.", wp)
                        sort_metric = gb.get("sort", {}).get("metric", "")
                        if sort_metric in FIELD_CORRECTIONS:
                            add("error", f"Wrong field name '{sort_metric}' in group_by sort. Use '{FIELD_CORRECTIONS[sort_metric]}'.", wp)

                    for field_str in [search_q, metric]:
                        for match in re.findall(r"@\w+", field_str):
                            if match in FIELD_CORRECTIONS:
                                add("error", f"Wrong field name '{match}'. Use '{FIELD_CORRECTIONS[match]}'.", wp)

                    # Check group_by presence in timeseries
                    if wt == "timeseries" and "group_by" not in q:
                        add("warning", "Timeseries query missing 'group_by'. Add '\"group_by\": []' explicitly.", wp)

    return issues


def main():
    if len(sys.argv) < 2:
        print("Usage: python validate_dashboard.py <dashboard.json>")
        sys.exit(1)

    path = sys.argv[1]
    with open(path) as f:
        dashboard = json.load(f)

    issues = validate(dashboard)

    if not issues:
        print("✓ No issues found. Dashboard JSON looks ready to import.")
        sys.exit(0)

    errors = [i for i in issues if i["level"] == "error"]
    warnings = [i for i in issues if i["level"] == "warning"]

    if errors:
        print(f"\n✗ {len(errors)} error(s) found (will likely break import or rendering):\n")
        for i, issue in enumerate(errors, 1):
            loc = f"  @ {issue['path']}" if issue["path"] else ""
            print(f"  {i}. {issue['message']}{loc}")

    if warnings:
        print(f"\n⚠ {len(warnings)} warning(s) (may cause unexpected behavior):\n")
        for i, issue in enumerate(warnings, 1):
            loc = f"  @ {issue['path']}" if issue["path"] else ""
            print(f"  {i}. {issue['message']}{loc}")

    print()
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
