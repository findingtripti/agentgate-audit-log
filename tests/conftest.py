"""Shared pytest fixtures for all AgentGate modules."""
import pytest

from audit.schema import AuditEvent


@pytest.fixture
def log_path(tmp_path):
    """A fresh, empty audit log file path for each test (auto-deleted)."""
    return str(tmp_path / "audit.jsonl")


@pytest.fixture
def make_event():
    """Factory that builds a mock AuditEvent. Override fields as needed."""
    def _make(decision="allow", **kwargs):
        defaults = dict(
            agent="mock-agent-1",
            tool="mock_tool",
            decision=decision,
            session_id="mock-session-1",
            reason="mock data",
        )
        defaults.update(kwargs)
        return AuditEvent(**defaults)
    return _make
