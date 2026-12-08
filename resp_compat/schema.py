"""CTS schema validation and cts_refer.md documentation generator."""

from __future__ import annotations

import json
from collections import defaultdict
from typing import Any, Dict, List, Tuple

from resp_compat.version import (
    REDIS_ALL_VERSIONS,
    VALKEY_REPORT_VERSIONS,
    format_short_version,
    get_test_since,
    parse_version,
)

VALID_CATEGORIES = {
    "generic",
    "string",
    "hash",
    "list",
    "set",
    "sorted_set",
    "stream",
    "bitmap",
    "geo",
    "hyperloglog",
    "pubsub",
    "scripting",
    "transaction",
    "connection",
    "server",
    "cluster",
    "resp3",
    "array",
    "pathhash",
    "vector_set",
}

VALID_SPECS = {"both", "redis", "valkey"}
VALID_TAGS = {"standalone", "cluster"}


def validate_cts(tests: List[Dict[str, Any]]) -> List[str]:
    """Validate cts.json entries and return a list of error strings (empty if valid)."""
    errors: List[str] = []
    if not isinstance(tests, list) or not tests:
        return ["cts.json must be a non-empty JSON array"]

    seen_keys = set()
    for idx, t in enumerate(tests):
        if not isinstance(t, dict):
            errors.append(f"Case #{idx}: must be a JSON object")
            continue
        name = t.get("name")
        if not isinstance(name, str) or not name.strip():
            errors.append(f"Case #{idx}: missing or empty 'name'")

        tags = t.get("tags")
        if tags is not None and tags not in VALID_TAGS:
            errors.append(f"Case #{idx} ({name}): invalid tags {tags!r}")

        dedup_key = (name, tags)
        if dedup_key in seen_keys:
            errors.append(f"Case #{idx} ({name}): duplicate (name, tags) = {dedup_key!r}")
        seen_keys.add(dedup_key)

        cmds = t.get("command")
        results = t.get("result")
        if not isinstance(cmds, list) or not cmds:
            errors.append(f"Case #{idx} ({name}): 'command' must be a non-empty list")
        if not isinstance(results, list):
            errors.append(f"Case #{idx} ({name}): 'result' must be a list")
        if isinstance(cmds, list) and isinstance(results, list) and len(cmds) != len(results):
            errors.append(
                f"Case #{idx} ({name}): len(command)={len(cmds)} != len(result)={len(results)}"
            )

        since = t.get("since")
        if not isinstance(since, str) or not since.strip():
            errors.append(f"Case #{idx} ({name}): missing 'since'")
        else:
            try:
                parse_version(since)
            except ValueError as exc:
                errors.append(f"Case #{idx} ({name}): invalid since {since!r}: {exc}")

        if "valkey_since" in t and t["valkey_since"] is not None:
            try:
                parse_version(t["valkey_since"])
            except ValueError as exc:
                errors.append(f"Case #{idx} ({name}): invalid valkey_since: {exc}")

        spec = t.get("spec", "both")
        if spec not in VALID_SPECS:
            errors.append(f"Case #{idx} ({name}): invalid spec {spec!r}")

        cat = t.get("category")
        if cat is not None and cat not in VALID_CATEGORIES:
            errors.append(f"Case #{idx} ({name}): invalid category {cat!r}")

    return errors


def _extract_primary_command(test: Dict[str, Any]) -> str:
    """Infer the primary command tested by a CTS case from its name or final command."""
    name = test["name"].lower()
    # Strip trailing ' command', ' with ...', etc.
    for sep in (" with ", " command", " (", " - "):
        if sep in name:
            name = name.split(sep, 1)[0]
    return name.strip().upper()


def generate_cts_refer_markdown(tests: List[Dict[str, Any]]) -> str:
    """Generate an up-to-date cts_refer.md from cts.json covering Redis 1.0–8.12 & Valkey 7.2–9.2."""
    redis_cols = ["4.0.0", "5.0.0", "6.0.0", "6.2.0", "7.0.0", "7.2.0", "7.4.0", "8.0.0", "8.2.0", "8.4.0", "8.6.0", "8.8.0", "8.10.0", "8.12.0"]
    valkey_cols = VALKEY_REPORT_VERSIONS

    by_cat: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for t in tests:
        if t.get("skipped"):
            continue
        by_cat[t.get("category", "other")].append(t)

    lines: List[str] = [
        "# CTS Supported Commands & Version Matrix",
        "",
        "> This document is auto-generated from `cts.json` via `python3 scripts/generate_cts_refer.py`.",
        "> It covers both **Redis (1.0 – 8.12)** and **Valkey (7.2 – 9.2)** specifications, plus **RESP3** protocol checks.",
        "",
        f"- **Total active test cases**: {sum(len(v) for v in by_cat.values())}",
        f"- **Categories**: {len(by_cat)}",
        f"- **Redis target versions**: {', '.join(format_short_version(v) for v in redis_cols)}",
        f"- **Valkey target versions**: {', '.join(format_short_version(v) for v in valkey_cols)}",
        "",
        "## Coverage Summary by Category",
        "",
        "| Category | Total Cases | Standalone-only | Cluster-only | Dual-mode | Redis Spec | Valkey Spec |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]

    for cat in sorted(by_cat.keys()):
        items = by_cat[cat]
        s_only = sum(1 for t in items if t.get("tags") == "standalone")
        c_only = sum(1 for t in items if t.get("tags") == "cluster")
        both_m = len(items) - s_only - c_only
        r_cnt = sum(1 for t in items if get_test_since(t, "redis") is not None)
        v_cnt = sum(1 for t in items if get_test_since(t, "valkey") is not None)
        lines.append(f"| **{cat}** | {len(items)} | {s_only} | {c_only} | {both_m} | {r_cnt} | {v_cnt} |")

    lines.append("")
    lines.append("## Detailed Command Test Cases")
    lines.append("")

    for cat in sorted(by_cat.keys()):
        items = by_cat[cat]
        lines.append(f"### {cat.replace('_', ' ').title()} ({len(items)} cases)")
        lines.append("")
        lines.append("| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |")
        lines.append("|---|---|---|---|---|---|")
        for t in sorted(items, key=lambda x: (parse_version(x["since"]), x["name"], str(x.get("tags") or ""))):
            mode = t.get("tags") or "both"
            spec = t.get("spec", "both")
            r_since = get_test_since(t, "redis") or "—"
            v_since = get_test_since(t, "valkey") or "—"
            proto = "RESP3" if t.get("resp3") else "RESP2"
            lines.append(f"| `{t['name']}` | {mode} | {spec} | {r_since} | {v_since} | {proto} |")
        lines.append("")

    return "\n".join(lines) + "\n"
