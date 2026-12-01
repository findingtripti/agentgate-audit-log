"""Audit event schema.

One AuditEvent = one line in the audit log.
Required fields from the assignment: timestamp, agent, tool, decision,
previous-record hash. Extra fields: request_id, session_id, reason, hash.
"""
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
import uuid

# Decision values (confirm the exact names with the policy owner later).
VALID_DECISIONS = ("allow", "deny", "require_approval")


@dataclass
class AuditEvent:
    agent: str
    tool: str
    decision: str
    session_id: str
    reason: str = ""
    request_id: str = ""
    timestamp: str = ""
    prev_hash: str = ""   # filled in by the logger
    hash: str = ""        # filled in by the logger

    def __post_init__(self):
        if self.decision not in VALID_DECISIONS:
            raise ValueError(
                f"decision must be one of {VALID_DECISIONS}, got {self.decision!r}"
            )
        if not self.timestamp:
            self.timestamp = datetime.now(timezone.utc).isoformat()
        if not self.request_id:
            self.request_id = str(uuid.uuid4())

    def to_dict(self) -> dict:
        return asdict(self)
