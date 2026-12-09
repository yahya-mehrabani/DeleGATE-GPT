#!/usr/bin/env python3
"""Validate lifecycle fixture structure and stable IDs; does not execute broker semantics."""
import json
from pathlib import Path
PATH = Path("schemas/pebc/v0.1.0/lifecycle-test-vectors.json")
REQUIRED = {"id", "profile", "category", "setup", "action", "expect"}
def main():
    data = json.loads(PATH.read_text(encoding="utf-8"))
    if data.get("format_version") != "1.0" or data.get("contract_version") != "0.1.0-draft":
        raise SystemExit("unsupported lifecycle vector format or contract version")
    vectors = data.get("vectors")
    if not isinstance(vectors, list) or not vectors:
        raise SystemExit("vectors must be a non-empty array")
    ids = set()
    for item in vectors:
        if not isinstance(item, dict) or not REQUIRED <= item.keys():
            raise SystemExit("vector missing required fields")
        if item["id"] in ids:
            raise SystemExit("duplicate vector id: " + str(item["id"]))
        ids.add(item["id"])
        if item["profile"] not in {"P0", "P1", "P2"}:
            raise SystemExit("invalid profile: " + str(item["id"]))
        if not all(isinstance(item[k], dict) for k in ("setup", "action", "expect")):
            raise SystemExit("setup/action/expect must be objects: " + str(item["id"]))
    print(f"Lifecycle fixture integrity: {len(vectors)} vectors; {len(ids)} unique IDs")
    print("NOTE: fixture structure only; lifecycle behavior is not executed.")
if __name__ == "__main__":
    main()
