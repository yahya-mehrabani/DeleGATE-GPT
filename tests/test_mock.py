from delegate.mock import run_mock
from delegate.models import OutcomeStatus


def test_mock_worker_is_deterministic_noop_contract():
    result = run_mock("task-1", "worker-1", "describe a change")
    assert result.status is OutcomeStatus.SUCCEEDED
    assert result.exit_code == 0
    assert len(result.events) == 1
    assert "No repository files" in result.limitations[0]


def test_mock_rejects_empty_objective():
    result = run_mock("task-1", "worker-1", " ")
    assert result.status is OutcomeStatus.FAILED
