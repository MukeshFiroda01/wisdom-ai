"""Shared, dependency-free experiment metadata and reproducibility helpers."""
from __future__ import annotations
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
from typing import Any

@dataclass(frozen=True)
class ExperimentRecord:
    division: str
    experiment: str
    hypothesis: str
    method: str
    assumptions: tuple[str, ...]
    inputs: dict[str, Any]
    outputs: dict[str, Any]
    limitations: tuple[str, ...]
    status: str = "prototype_not_validated"

    def to_json(self) -> str:
        payload = asdict(self)
        payload["created_utc"] = datetime.now(timezone.utc).isoformat()
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
        payload["content_sha256"] = hashlib.sha256(canonical.encode()).hexdigest()
        return json.dumps(payload, indent=2, sort_keys=True, default=str)
