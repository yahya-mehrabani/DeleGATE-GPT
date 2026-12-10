from datetime import datetime, timedelta, timezone

from delegate.models import EvidenceLevel, ExecutionContext, IsolationEvidence
from delegate.policy import PolicyEngine


def test_mock_is_allowed_without_isolation():
    ctx = ExecutionContext("t1", "w1", "fp1", is_mock=True)
    result = PolicyEngine().evaluate_dispatch(ctx)
    assert result.allowed
    assert result.code == "MOCK_ALLOWED"


def test_real_worker_without_isolation_is_blocked():
    ctx = ExecutionContext("t1", "w1", "fp1")
    result = PolicyEngine().evaluate_dispatch(ctx)
    assert not result.allowed
    assert result.code == "ISOLATION_UNVERIFIED"


def test_declared_isolation_is_not_verified():
    evidence = IsolationEvidence(
        EvidenceLevel.DECLARED, "fp1", "docker", datetime.now(timezone.utc)
    )
    ctx = ExecutionContext("t1", "w1", "fp1", isolation_evidence=evidence)
    result = PolicyEngine().evaluate_dispatch(ctx)
    assert not result.allowed
    assert result.code == "ISOLATION_EVIDENCE_STALE_OR_MISMATCHED"


def test_fingerprint_mismatch_is_blocked():
    evidence = IsolationEvidence(
        EvidenceLevel.VERIFIED, "other", "test-backend", datetime.now(timezone.utc)
    )
    ctx = ExecutionContext("t1", "w1", "fp1", isolation_evidence=evidence)
    assert not PolicyEngine().evaluate_dispatch(ctx).allowed


def test_expired_evidence_is_blocked():
    now = datetime.now(timezone.utc)
    evidence = IsolationEvidence(
        EvidenceLevel.VERIFIED, "fp1", "test-backend",
        now - timedelta(days=2), now - timedelta(days=1)
    )
    ctx = ExecutionContext("t1", "w1", "fp1", isolation_evidence=evidence)
    assert not PolicyEngine().evaluate_dispatch(ctx, now=now).allowed


def test_even_verified_isolation_does_not_enable_unimplemented_real_runtime():
    now = datetime.now(timezone.utc)
    evidence = IsolationEvidence(EvidenceLevel.VERIFIED, "fp1", "test-backend", now)
    ctx = ExecutionContext("t1", "w1", "fp1", isolation_evidence=evidence)
    result = PolicyEngine().evaluate_dispatch(ctx, now=now)
    assert not result.allowed
    assert result.code == "REAL_RUNTIME_NOT_IMPLEMENTED"
