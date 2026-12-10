"""Deterministic DAG validation and mock-only workflow execution."""
from __future__ import annotations

from dataclasses import dataclass

from .mock import run_mock
from .models import OutcomeStatus, WorkerOutcome


@dataclass(frozen=True)
class TaskSpec:
    task_id: str
    objective: str
    depends_on: tuple[str, ...] = ()


@dataclass(frozen=True)
class TaskResult:
    task_id: str
    outcome: WorkerOutcome


@dataclass(frozen=True)
class WorkflowResult:
    status: OutcomeStatus
    ordered_task_ids: tuple[str, ...]
    results: tuple[TaskResult, ...]
    blocked_task_ids: tuple[str, ...] = ()


def topological_order(tasks: tuple[TaskSpec, ...] | list[TaskSpec]) -> tuple[str, ...]:
    by_id: dict[str, TaskSpec] = {}
    for task in tasks:
        if not task.task_id or task.task_id in by_id:
            raise ValueError(f"Task IDs must be non-empty and unique: {task.task_id!r}")
        by_id[task.task_id] = task

    for task in tasks:
        missing = set(task.depends_on) - by_id.keys()
        if missing:
            raise ValueError(f"Task {task.task_id!r} has unknown dependencies: {sorted(missing)}")
        if task.task_id in task.depends_on:
            raise ValueError(f"Task {task.task_id!r} cannot depend on itself.")

    pending = {task.task_id: list(dict.fromkeys(task.depends_on)) for task in tasks}
    order: list[str] = []
    while pending:
        ready = [task.task_id for task in tasks if task.task_id in pending and not pending[task.task_id]]
        if not ready:
            raise ValueError(f"Workflow contains a dependency cycle: {sorted(pending)}")
        for task_id in ready:
            order.append(task_id)
            del pending[task_id]
        for dependencies in pending.values():
            dependencies[:] = [dep for dep in dependencies if dep not in ready]
    return tuple(order)


def run_mock_workflow(tasks: tuple[TaskSpec, ...] | list[TaskSpec]) -> WorkflowResult:
    """Run only the no-op mock worker; no subprocess, filesystem or agent calls."""
    order = topological_order(tasks)
    by_id = {task.task_id: task for task in tasks}
    completed: set[str] = set()
    results: list[TaskResult] = []
    blocked: list[str] = []

    for task_id in order:
        task = by_id[task_id]
        if not set(task.depends_on).issubset(completed):
            blocked.append(task_id)
            continue
        outcome = run_mock(task.task_id, "mock-worker", task.objective)
        results.append(TaskResult(task_id, outcome))
        if outcome.status is OutcomeStatus.SUCCEEDED:
            completed.add(task_id)
        else:
            blocked.append(task_id)

    status = OutcomeStatus.SUCCEEDED if not blocked else OutcomeStatus.PARTIAL
    return WorkflowResult(status, order, tuple(results), tuple(blocked))
