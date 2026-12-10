#!/usr/bin/env python3
"""Cross-validate RFC 8785 JCS canonical bytes and SHA-256 using Python and Node."""

from __future__ import annotations

import base64
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

import rfc8785

ROOT = Path(__file__).resolve().parents[1]
VECTOR_PATH = ROOT / "schemas/pebc/v0.1.0/jcs-vectors.json"
NODE_SCRIPT = ROOT / "scripts/verify-jcs-node.cjs"
ARTIFACT_DIR = ROOT / "artifacts/jcs-interoperability"


def main() -> int:
    document = json.loads(VECTOR_PATH.read_text(encoding="utf-8"))
    vectors: list[dict[str, Any]] = document["vectors"]
    if not vectors:
        raise SystemExit("JCS vector corpus is empty")

    from delegate.strict_json import loads_strict_json

    python_results: list[dict[str, str]] = []
    for vector in vectors:
        value = loads_strict_json(vector["input"].encode("utf-8"))
        canonical = rfc8785.dumps(value)
        if not isinstance(canonical, bytes):
            raise TypeError("rfc8785.dumps must return bytes")
        expected = vector["expected_canonical"].encode("utf-8")
        if canonical != expected:
            raise AssertionError(
                f'{vector["id"]}: Python bytes differ from golden vector; '
                f"expected={expected.hex()} actual={canonical.hex()}"
            )
        python_results.append(
            {
                "id": vector["id"],
                "canonical_utf8_base64": base64.b64encode(canonical).decode("ascii"),
                "canonical_utf8_hex": canonical.hex(),
                "sha256": hashlib.sha256(canonical).hexdigest(),
            }
        )

    node_input = json.dumps(vectors, ensure_ascii=False, separators=(",", ":"))
    node = subprocess.run(
        ["node", str(NODE_SCRIPT)],
        input=node_input,
        text=True,
        encoding="utf-8",
        capture_output=True,
        check=True,
        cwd=ROOT,
    )
    node_report = json.loads(node.stdout)
    node_results = node_report["results"]
    if len(node_results) != len(vectors):
        raise AssertionError("Node.js result count does not match vector count")

    comparisons = []
    for vector, py, js in zip(vectors, python_results, node_results, strict=True):
        if py["id"] != js["id"] or py["id"] != vector["id"]:
            raise AssertionError("Vector ordering/identity mismatch")
        if py["canonical_utf8_base64"] != js["canonical_utf8_base64"]:
            raise AssertionError(f'{py["id"]}: canonical UTF-8 bytes differ')
        if py["sha256"] != js["sha256"]:
            raise AssertionError(f'{py["id"]}: SHA-256 digests differ')
        expected_digest = hashlib.sha256(
            vector["expected_canonical"].encode("utf-8")
        ).hexdigest()
        if py["sha256"] != expected_digest:
            raise AssertionError(f'{py["id"]}: digest differs from golden bytes')
        comparisons.append(
            {
                "id": py["id"],
                "source": vector["source"],
                "canonical_utf8_base64": py["canonical_utf8_base64"],
                "canonical_utf8_hex": py["canonical_utf8_hex"],
                "sha256_python": py["sha256"],
                "sha256_node": js["sha256"],
                "canonical_bytes_equal": True,
                "sha256_equal": True,
            }
        )

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    report = {
        "profile": "RFC8785-JCS-SHA256",
        "status": "PASS",
        "vector_count": len(vectors),
        "python": {
            "implementation": "rfc8785",
            "version": importlib.metadata.version("rfc8785"),
            "runtime": sys.version,
        },
        "node": node_report,
        "comparisons": comparisons,
    }
    output_path = ARTIFACT_DIR / "cross-implementation-results.json"
    output_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    summary = [
        "# RFC 8785 JCS interoperability",
        "",
        f"- Status: PASS ({len(vectors)}/{len(vectors)} vectors)",
        f'- Python: rfc8785 {report["python"]["version"]}',
        f'- Node.js: canonicalize {node_report["version"]} / {node_report["runtime"]}',
        "- Canonical UTF-8 bytes: exact match for every vector",
        "- SHA-256: exact match for every vector",
        "",
        "| Vector | Bytes | SHA-256 | Result |",
        "|---|---:|---|---|",
    ]
    for item in comparisons:
        byte_count = len(base64.b64decode(item["canonical_utf8_base64"]))
        summary.append(
            f'| {item["id"]} | {byte_count} | {item["sha256_python"]} | PASS |'
        )
    summary.extend(
        [
            "",
            "Full canonical UTF-8 bytes (hex/base64), provenance and both digest outputs "
            "are in cross-implementation-results.json.",
            "",
        ]
    )
    summary_path = ARTIFACT_DIR / "summary.md"
    summary_path.write_text("\n".join(summary), encoding="utf-8")
    print("\n".join(summary))
    print(f"Machine-readable report: {output_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
