import pytest

from delegate.models import OutcomeStatus
from delegate.workflow import TaskSpec, run_mock_workflow, topological_order


def test_topological_order_is_stable_and_respects_dependencies():
    tasks = [
        TaskSpec("build", "build", ("lint",)),
        TaskSpec("lint", "lint"),
        TaskSpec("docs", "docs"),
    ]
    assert topological_order(tasks) == ("lint", "docs", "build")


def test_unknown_dependency_is_rejected():
    with pytest.raises(ValueError, match="unknown dependencies"):
        topological_order([TaskSpec("a", "A", ("missing",))])


def test_cycle_is_rejected():
    with pytest.raises(ValueError, match="cycle"):
        topological_order([TaskSpec("a", "A", ("b",)), TaskSpec("b", "B", ("a",))])


def test_mock_workflow_completes_without_real_execution():
    result = run_mock_workflow([TaskSpec("a", "first"), TaskSpec("b", "second", ("a",))])
    assert result.status is OutcomeStatus.SUCCEEDED
    assert result.ordered_task_ids == ("a", "b")
    assert len(result.results) == 2
    assert all("No repository files" in r.outcome.limitations[0] for r in result.results)


def test_duplicate_ids_are_rejected():
    with pytest.raises(ValueError, match="unique"):
        topological_order([TaskSpec("a", "A"), TaskSpec("a", "B")])
