"""Deterministic mock worker; never evaluates repository code or invokes an agent."""
from __future__ import annotations

from datetime import datetime, timezone

from .models import OutcomeStatus, WorkerEvent, WorkerOutcome


def run_mock(task_id: str, worker_id: str, objective: str) -> WorkerOutcome:
    if not task_id or not worker_id or not objective.strip():
        return WorkerOutcome(OutcomeStatus.FAILED, None, "Missing task, worker, or objective.")
    now = datetime.now(timezone.utc)
    event = WorkerEvent(
        task_id=task_id,
        worker_id=worker_id,
        event_type="mock.completed",
        timestamp=now,
        payload={"objective_received": True},
    )
    return WorkerOutcome(
        status=OutcomeStatus.SUCCEEDED,
        exit_code=0,
        summary="Mock worker completed its deterministic no-op.",
        events=(event,),
        limitations=("No repository files were read or changed.", "No coding agent was invoked."),
    )
