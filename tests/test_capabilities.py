from datetime import datetime, timedelta, timezone

import pytest

from delegate.capabilities import CapabilityEvidence, CapabilityRegistry, fingerprint_configuration
from delegate.models import EvidenceLevel


def test_fingerprint_is_stable_across_key_order():
    assert fingerprint_configuration({"a": 1, "b": {"x": True}}) == fingerprint_configuration({"b": {"x": True}, "a": 1})


def test_fingerprint_refuses_secret_fields():
    with pytest.raises(ValueError):
        fingerprint_configuration({"provider": {"api_key": "do-not-hash"}})


def test_declared_evidence_never_counts_as_verified():
    now = datetime.now(timezone.utc)
    fp = fingerprint_configuration({"agent": "mock"})
    registry = CapabilityRegistry()
    registry.add(CapabilityEvidence("jsonl", EvidenceLevel.DECLARED, fp, "docs", now))
    assert not registry.is_verified("jsonl", fp, now=now)


def test_expired_verified_evidence_is_not_current():
    now = datetime.now(timezone.utc)
    fp = fingerprint_configuration({"agent": "mock"})
    registry = CapabilityRegistry()
    registry.add(CapabilityEvidence("sandbox", EvidenceLevel.VERIFIED, fp, "probe", now-timedelta(days=2), now-timedelta(days=1)))
    assert not registry.is_verified("sandbox", fp, now=now)


def test_invalidation_removes_only_matching_configuration():
    now = datetime.now(timezone.utc)
    fp1 = fingerprint_configuration({"agent": "one"})
    fp2 = fingerprint_configuration({"agent": "two"})
    registry = CapabilityRegistry()
    registry.add(CapabilityEvidence("version", EvidenceLevel.OBSERVED, fp1, "probe", now))
    registry.add(CapabilityEvidence("version", EvidenceLevel.OBSERVED, fp2, "probe", now))
    assert registry.invalidate_configuration(fp1) == 1
    assert len(registry.query("version", fp2)) == 1


def test_newer_unknown_evidence_invalidates_older_verified_claim():
    now = datetime.now(timezone.utc)
    fp = fingerprint_configuration({"agent": "mock"})
    registry = CapabilityRegistry()
    registry.add(CapabilityEvidence("sandbox", EvidenceLevel.VERIFIED, fp, "probe", now-timedelta(minutes=2)))
    registry.add(CapabilityEvidence("sandbox", EvidenceLevel.UNKNOWN, fp, "failed-refresh", now))
    assert not registry.is_verified("sandbox", fp, now=now)


def test_naive_current_time_is_rejected():
    registry = CapabilityRegistry()
    with pytest.raises(ValueError, match="timezone-aware"):
        registry.is_verified("x", "fp", now=datetime(2026, 12, 9))
