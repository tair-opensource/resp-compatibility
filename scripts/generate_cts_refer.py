#!/usr/bin/env python3
"""Validate cts.json and regenerate cts_refer.md."""

from __future__ import annotations

import json
import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from resp_compat.schema import generate_cts_refer_markdown, validate_cts


def main() -> None:
    cts_path = os.path.join(REPO_ROOT, "cts.json")
    refer_path = os.path.join(REPO_ROOT, "cts_refer.md")
    with open(cts_path, "r", encoding="utf-8") as f:
        tests = json.load(f)

    errors = validate_cts(tests)
    if errors:
        print("cts.json validation FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        sys.exit(1)

    md = generate_cts_refer_markdown(tests)
    with open(refer_path, "w", encoding="utf-8") as f:
        f.write(md)
    print(f"Validated {len(tests)} CTS cases and regenerated {refer_path}")


if __name__ == "__main__":
    main()
