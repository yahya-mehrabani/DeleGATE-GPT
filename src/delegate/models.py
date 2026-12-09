"""Small, serializable domain contracts for the initial prototype."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum
from typing import Any


class EvidenceLevel(StrEnum):
    VERIFIED = "Verified"
    OBSERVED = "Observed"
    DECLARED = "Declared"
    INFERRED = "Inferred"
    UNKNOWN = "Unknown"
    CONTRADICTED = "Contradicted"


class OutcomeStatus(StrEnum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    BLOCKED = "blocked"
    PARTIAL = "partial"
    CANCELLED = "cancelled"
    TIMED_OUT = "timed_out"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class IsolationEvidence:
    level: EvidenceLevel
    fingerprint: str
    backend: str
    verified_at: datetime | None = None
    expires_at: datetime | None = None
    source: str = ""
    limitations: tuple[str, ...] = ()

    def is_current_for(self, fingerprint: str, now: datetime | None = None) -> bool:
        now = now or datetime.now(timezone.utc)
        if self.level is not EvidenceLevel.VERIFIED:
            return False
        if not self.fingerprint or self.fingerprint != fingerprint:
            return False
        if self.verified_at is None or self.verified_at.tzinfo is None:
            return False
        if self.expires_at is not None:
            if self.expires_at.tzinfo is None or now >= self.expires_at:
                return False
        return True


@dataclass(frozen=True)
class ExecutionContext:
    task_id: str
    worker_id: str
    configuration_fingerprint: str
    unattended: bool = True
    is_mock: bool = False
    permitted_effects: tuple[str, ...] = ()
    isolation_evidence: IsolationEvidence | None = None


@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    code: str
    reason: str
    checked_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(frozen=True)
class WorkerEvent:
    task_id: str
    worker_id: str
    event_type: str
    timestamp: datetime
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class WorkerOutcome:
    status: OutcomeStatus
    exit_code: int | None
    summary: str
    events: tuple[WorkerEvent, ...] = ()
    limitations: tuple[str, ...] = ()
