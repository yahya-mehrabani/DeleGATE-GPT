"""Deterministic, fail-closed dispatch policy."""
from __future__ import annotations

from datetime import datetime, timezone

from .models import ExecutionContext, PolicyDecision


class PolicyEngine:
    """Policy decisions are deterministic and never delegated to workers or models."""

    def evaluate_dispatch(
        self, context: ExecutionContext, *, now: datetime | None = None
    ) -> PolicyDecision:
        now = now or datetime.now(timezone.utc)

        if not context.task_id or not context.worker_id:
            return PolicyDecision(False, "INVALID_IDENTITY", "Task and worker IDs are required.")
        if not context.configuration_fingerprint:
            return PolicyDecision(
                False, "MISSING_FINGERPRINT", "A configuration fingerprint is required."
            )

        # A deterministic mock is the only execution mode available in this prototype.
        # It does not launch a vendor agent or execute repository-controlled code.
        if context.is_mock:
            return PolicyDecision(True, "MOCK_ALLOWED", "Deterministic mock execution is allowed.")

        if not context.unattended:
            return PolicyDecision(
                False,
                "INTERACTIVE_PATH_UNIMPLEMENTED",
                "Interactive approval workflow is not implemented in this prototype.",
            )

        evidence = context.isolation_evidence
        if evidence is None:
            return PolicyDecision(
                False, "ISOLATION_UNVERIFIED", "No isolation evidence was supplied."
            )
        if not evidence.is_current_for(context.configuration_fingerprint, now):
            return PolicyDecision(
                False,
                "ISOLATION_EVIDENCE_STALE_OR_MISMATCHED",
                "Isolation evidence is not Verified, current, and bound to this configuration.",
            )
        return PolicyDecision(
            False,
            "REAL_RUNTIME_NOT_IMPLEMENTED",
            "Isolation evidence alone is insufficient: no approved runtime/agent adapter is implemented.",
        )
