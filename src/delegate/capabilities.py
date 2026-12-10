"""Configuration fingerprints and conservative capability evidence registry."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from .models import EvidenceLevel

_SECRET_KEY = re.compile(r"(?:secret|token|password|credential|authorization|api[_-]?key)", re.I)


def fingerprint_configuration(configuration: dict[str, Any]) -> str:
    """Hash sanitized configuration; refuse likely secret-bearing fields."""
    def inspect(value: Any, path: str = "$") -> None:
        if isinstance(value, dict):
            for key, child in value.items():
                if _SECRET_KEY.search(str(key)):
                    raise ValueError(f"Secret-like configuration key is not fingerprintable: {path}.{key}")
                inspect(child, f"{path}.{key}")
        elif isinstance(value, (list, tuple)):
            for index, child in enumerate(value):
                inspect(child, f"{path}[{index}]")

    inspect(configuration)
    canonical = json.dumps(configuration, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class CapabilityEvidence:
    capability: str
    level: EvidenceLevel
    configuration_fingerprint: str
    source: str
    observed_at: datetime
    expires_at: datetime | None = None
    limitations: tuple[str, ...] = ()


class CapabilityRegistry:
    """In-memory registry; evidence never upgrades itself or overrides policy."""

    def __init__(self) -> None:
        self._records: list[CapabilityEvidence] = []

    def add(self, evidence: CapabilityEvidence) -> None:
        if not evidence.capability.strip() or not evidence.source.strip():
            raise ValueError("Capability and evidence source are required.")
        if evidence.observed_at.tzinfo is None:
            raise ValueError("Evidence timestamps must be timezone-aware.")
        if evidence.expires_at is not None and evidence.expires_at.tzinfo is None:
            raise ValueError("Evidence expiry must be timezone-aware.")
        self._records.append(evidence)

    def invalidate_configuration(self, fingerprint: str) -> int:
        before = len(self._records)
        self._records = [r for r in self._records if r.configuration_fingerprint != fingerprint]
        return before - len(self._records)

    def query(self, capability: str, fingerprint: str) -> tuple[CapabilityEvidence, ...]:
        matching = [
            r for r in self._records
            if r.capability == capability and r.configuration_fingerprint == fingerprint
        ]
        return tuple(sorted(matching, key=lambda r: r.observed_at, reverse=True))

    def is_verified(
        self, capability: str, fingerprint: str, *, now: datetime | None = None
    ) -> bool:
        now = now or datetime.now(timezone.utc)
        if now.tzinfo is None:
            raise ValueError("Current time must be timezone-aware.")
        records = self.query(capability, fingerprint)
        if not records:
            return False
        # A newer Unknown/Declared/Contradicted observation must not be hidden
        # by an older Verified record.
        latest = records[0]
        if latest.level is not EvidenceLevel.VERIFIED:
            return False
        if latest.expires_at is not None and now >= latest.expires_at:
            return False
        return True
