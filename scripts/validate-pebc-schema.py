#!/usr/bin/env python3
"""Validate PEBC Draft 2020-12 vectors using Python jsonschema."""
import json, sys
from pathlib import Path
from jsonschema import Draft202012Validator, FormatChecker
root=Path(__file__).resolve().parents[1]
schema=json.loads((root/"schemas/pebc/v0.1.0/pebc.schema.json").read_text(encoding="utf-8"))
vectors=json.loads((root/"schemas/pebc/v0.1.0/test-vectors.json").read_text(encoding="utf-8"))
Draft202012Validator.check_schema(schema)
ok=0; failures=[]
for vector in vectors["vectors"]:
    target={"$schema":schema["$schema"],"$defs":schema["$defs"],"$ref":vector["target"]}
    errors=list(Draft202012Validator(target,format_checker=FormatChecker()).iter_errors(vector["instance"]))
    actual="valid" if not errors else "invalid"
    if actual != vector["expect"]:
        failures.append(f'{vector["id"]}: expected {vector["expect"]}, got {actual}: '+ "; ".join(e.message for e in errors[:3]))
    else: ok+=1
print(f"Python jsonschema: {ok}/{len(vectors['vectors'])} vectors passed")
if failures: print("\n".join(failures),file=sys.stderr); sys.exit(1)
