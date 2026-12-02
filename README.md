# AgentGate: Audit Log and Testing Foundations (Phase One)

A small proof of concept for an append-only audit  log with a hash-chain. It also contains the shared pytest setup for the project.

> Status: draft. The schema is a Phase One proposal. Integration with the other modules will happen after Phase One is complete.
> All example data is **mock data**.

## What is here

```
audit/
  schema.py   AuditEvent: the shape of one log record
  log.py      append(), read_all(), verify(), compute_hash()
tests/
  conftest.py            shared fixtures (log_path, make_event)
  audit/test_log.py      recording and retrieval tests
  audit/test_chain.py    hash chain and tamper-detection tests
docs/
  example_records.json   example records (mock)
  hash-chain-design.md   how the hash chain works
  audit-testing-notes.md test cases, results, issues found
pytest.ini
```


## Setup

Python 3.12 is used. Install pytest:

    python -m pip install pytest

## Run the tests

From the project root folder:

    python -m pytest -v


## Quick Example

```python
from audit.schema import AuditEvent
from audit.log import append, read_all, verify

append("audit.jsonl", AuditEvent(agent="agent-1", tool="send_email",
                                 decision="deny", session_id="s1",
                                 reason="mock example"))
print(read_all("audit.jsonl"))
print(verify("audit.jsonl"))   # (True, None) if the chain is intact
```

`append` checks the log before writing. If the log is corrupted or has been tampered with, it raises a `CorruptedLogError` and does not write anything.


## Audit event fields
timestamp, request_id, session_id, agent, tool, decision (`allow` / `deny` / `require_approval`), reason, prev_hash, hash.

## Test conventions (for all modules)
- Test files go in `tests/<module>/` and are named `test_*.py`.
- Each test checks one behaviour and has a clear name.
- Tests use the `tmp_path` and `log_path` fixtures so real files are never touched.
- `make_event` from `conftest.py` creates mock events.
- Mock data is always labelled as mock.
- All tests are run with `python -m pytest -v` from the project root.

## Rules
- Do not commit passwords, API keys or credentials.
- Use only systems the team owns or has permission to test.
- Mock data and incomplete features are clearly labelled.

## Known limitations
- Deleting the last record from the log is not detected by `verify`.
- Editing the last record and recalculating its hash is not detected by `verify`.
- Concurrent writers are not handled; two writers at the same time could break the chain.
- `append` reads and verifies the whole file each time, so it will be slow for large logs.

Details are in `docs/hash-chain-design.md` and `docs/audit-testing-notes.md`.
