#!/usr/bin/env python3
"""Execute all checked-in PEBC lifecycle expected-outcome vectors against the offline model."""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from delegate.lifecycle_reference import evaluate_lifecycle_vector  # noqa: E402

VECTOR_PATH = ROOT / "schemas" / "pebc" / "v0.1.0" / "lifecycle-test-vectors.json"


def main() -> int:
    data = json.loads(VECTOR_PATH.read_text(encoding="utf-8"))
    vectors = data["vectors"]
    failures: list[str] = []
    profiles: Counter[str] = Counter()
    for vector in vectors:
        vector_id = vector["id"]
        profiles[vector["profile"]] += 1
        try:
            actual = evaluate_lifecycle_vector(vector)
            for key, expected in vector["expect"].items():
                if key not in actual:
                    failures.append(f"{vector_id}: missing result key {key!r}; actual={actual!r}")
                elif actual[key] != expected:
                    failures.append(
                        f"{vector_id}: {key} expected {expected!r}, got {actual[key]!r}"
                    )
        except Exception as exc:  # noqa: BLE001 - report the exact failing vector and continue.
            failures.append(f"{vector_id}: raised {type(exc).__name__}: {exc}")
    if failures:
        print(f"Lifecycle reference model: {len(vectors) - len(failures)}/{len(vectors)} vectors passed")
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    profile_summary = ", ".join(f"{key}={profiles[key]}" for key in sorted(profiles))
    print(f"Lifecycle reference model: {len(vectors)}/{len(vectors)} vectors passed ({profile_summary})")
    print("Scope: deterministic in-memory reference model only; no broker/provider/runtime was exercised.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
