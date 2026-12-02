"""Append-only, hash-chained audit log (proof of concept).

Storage: a JSONL file (one JSON record per line).
Append-only: this module only ever opens the file in "a" (append) mode.
There is deliberately no update or delete function.
Hash chain: every record stores the SHA-256 hash of the previous record,
so changing an old record breaks every record after it.
"""
import hashlib
import json
import os

from .schema import AuditEvent

GENESIS_HASH = "0" * 64  # prev_hash of the very first record


class CorruptedLogError(Exception):
    """Raised when the log is corrupted or tampered and cannot be extended."""


def compute_hash(record: dict) -> str:
    """SHA-256 of the record's content (everything except its own 'hash')."""
    data = {k: v for k, v in record.items() if k != "hash"}
    text = json.dumps(data, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_all(path: str) -> list:
    """Return all records in the log as a list of dicts."""
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _last_hash(path: str) -> str:
    records = read_all(path)
    return records[-1]["hash"] if records else GENESIS_HASH


def append(path: str, event: AuditEvent) -> dict:
    """Add one event to the end of the log and return the stored record.

    Refuses to write (CorruptedLogError) if the existing log fails
    verification, so new records are never added on top of a broken chain.
    """
    ok, bad_index = verify(path)
    if not ok:
        raise CorruptedLogError(
            f"Audit log is corrupted or tampered at record {bad_index}. "
            "Refusing to append."
        )
    event.prev_hash = _last_hash(path)
    record = event.to_dict()
    record["hash"] = compute_hash(record)
    with open(path, "a", encoding="utf-8") as f:  # "a" = append only
        f.write(json.dumps(record) + "\n")
    return record


def verify(path: str):
    """Check the whole chain.

    Returns (True, None) if valid, or (False, index) where index is the
    position (starting at 0) of the first bad record. A line that is not a complete, newline-terminated JSON object counts as a bad record.
    """
    if not os.path.exists(path):
        return True, None
    prev = GENESIS_HASH
    index = 0
    with open(path, "rb") as f:
        for line in f:
            if not line.strip():
                continue
            try:
                rec = json.loads(line.decode("utf-8"))
            except ValueError:  # invalid JSON or invalid UTF-8
                return False, index
            if (
                not line.endswith(b"\n")
                or not isinstance(rec, dict)
                or rec.get("prev_hash") != prev
                or rec.get("hash") != compute_hash(rec)
            ):
                return False, index
            prev = rec["hash"]
            index += 1
    return True, None
    