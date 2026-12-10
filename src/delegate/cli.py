"""Command-line entry point."""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict

from .mock import run_mock
from .models import ExecutionContext
from .policy import PolicyEngine


def _jsonable(value):
    if hasattr(value, "value"):
        return value.value
    if hasattr(value, "isoformat"):
        return value.isoformat()
    if isinstance(value, tuple):
        return [_jsonable(item) for item in value]
    if isinstance(value, dict):
        return {k: _jsonable(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_jsonable(v) for v in value]
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="delegate")
    sub = parser.add_subparsers(dest="command", required=True)

    policy = sub.add_parser("policy-check", help="Evaluate a fail-closed dispatch request.")
    policy.add_argument("--task-id", required=True)
    policy.add_argument("--worker-id", required=True)
    policy.add_argument("--fingerprint", required=True)
    policy.add_argument("--mock", action="store_true")

    mock = sub.add_parser("mock-run", help="Run the deterministic no-op mock worker.")
    mock.add_argument("--task-id", required=True)
    mock.add_argument("--worker-id", required=True)
    mock.add_argument("--objective", required=True)

    args = parser.parse_args(argv)
    if args.command == "policy-check":
        context = ExecutionContext(
            task_id=args.task_id,
            worker_id=args.worker_id,
            configuration_fingerprint=args.fingerprint,
            is_mock=args.mock,
        )
        decision = PolicyEngine().evaluate_dispatch(context)
        print(json.dumps(_jsonable(asdict(decision)), sort_keys=True))
        return 0 if decision.allowed else 2

    outcome = run_mock(args.task_id, args.worker_id, args.objective)
    print(json.dumps(_jsonable(asdict(outcome)), sort_keys=True))
    return 0 if outcome.status.value == "succeeded" else 1


if __name__ == "__main__":
    sys.exit(main())
