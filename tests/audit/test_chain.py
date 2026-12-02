"""Tests for the hash chain and verification."""
import json

import pytest

from audit.log import (
    GENESIS_HASH,
    CorruptedLogError,
    append,
    compute_hash,
    read_all,
    verify,
)


def _rewrite(path, records):
    """Helper that simulates an attacker editing the file directly."""
    with open(path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r) + "\n")


def test_first_record_uses_genesis_hash(log_path, make_event):
    rec = append(log_path, make_event())
    assert rec["prev_hash"] == GENESIS_HASH


def test_chain_links_records(log_path, make_event):
    a = append(log_path, make_event("allow"))
    b = append(log_path, make_event("deny"))
    c = append(log_path, make_event("require_approval"))
    assert b["prev_hash"] == a["hash"]
    assert c["prev_hash"] == b["hash"]


def test_stored_hash_matches_recomputed_hash(log_path, make_event):
    rec = append(log_path, make_event())
    assert rec["hash"] == compute_hash(rec)


def test_empty_log_is_valid(log_path):
    assert verify(log_path) == (True, None)


def test_clean_log_passes_verification(log_path, make_event):
    for _ in range(5):
        append(log_path, make_event())
    assert verify(log_path) == (True, None)


def test_edited_field_is_detected(log_path, make_event):
    for _ in range(3):
        append(log_path, make_event("deny"))
    records = read_all(log_path)
    records[1]["decision"] = "allow"  # tamper with the middle record
    _rewrite(log_path, records)
    assert verify(log_path) == (False, 1)


def test_deleted_middle_record_is_detected(log_path, make_event):
    for _ in range(3):
        append(log_path, make_event())
    records = read_all(log_path)
    del records[1]
    _rewrite(log_path, records)
    ok, bad = verify(log_path)
    assert ok is False and bad == 1


def test_reordered_records_are_detected(log_path, make_event):
    for _ in range(3):
        append(log_path, make_event())
    records = read_all(log_path)
    records[0], records[1] = records[1], records[0]
    _rewrite(log_path, records)
    assert verify(log_path)[0] is False


def test_corrupted_line_is_detected(log_path, make_event):
    append(log_path, make_event())
    with open(log_path, "a", encoding="utf-8") as f:
        f.write("this is not json\n")
    assert verify(log_path) == (False, 1)

@pytest.mark.parametrize("bad_line", [b"123\n", b"\xff\xfe\n"])
def test_unreadable_record_is_detected(log_path, make_event, bad_line):
    append(log_path, make_event())
    with open(log_path, "ab") as f:
        f.write(bad_line)
    assert verify(log_path) == (False, 1)


def test_missing_final_newline_blocks_append(log_path, make_event):
    append(log_path, make_event())
    with open(log_path, "rb") as f:
        before = f.read().rstrip()
    with open(log_path, "wb") as f:
        f.write(before)
    with pytest.raises(CorruptedLogError):
        append(log_path, make_event())
    with open(log_path, "rb") as f:
        assert f.read() == before  # nothing was written


def test_append_refuses_corrupted_log(log_path, make_event):
    """append must stop with a clear error on a corrupted line (issue 2)."""
    append(log_path, make_event())
    with open(log_path, "a", encoding="utf-8") as f:
        f.write("this is not json\n")
    with open(log_path, encoding="utf-8") as f:
        before = f.read()
    with pytest.raises(CorruptedLogError):
        append(log_path, make_event("deny"))
    with open(log_path, encoding="utf-8") as f:
        assert f.read() == before  # nothing was written


def test_append_refuses_tampered_log(log_path, make_event):
    """append must not add records on top of an edited record."""
    for _ in range(3):
        append(log_path, make_event("deny"))
    records = read_all(log_path)
    records[1]["decision"] = "allow"
    _rewrite(log_path, records)
    with pytest.raises(CorruptedLogError):
        append(log_path, make_event())


def test_deleting_last_record_is_NOT_detected(log_path, make_event):
    """Documents a KNOWN LIMITATION (see docs/hash-chain-design.md).

    Nothing after the last record points back to it, so removing it leaves a
    shorter but still valid chain.
    """
    for _ in range(3):
        append(log_path, make_event())
    records = read_all(log_path)
    _rewrite(log_path, records[:-1])
    assert verify(log_path) == (True, None)


def test_rehashed_last_record_is_NOT_detected(log_path, make_event):
    """KNOWN LIMITATION: an edited and re-hashed last record still verifies."""
    for _ in range(3):
        append(log_path, make_event("deny"))
    records = read_all(log_path)
    records[-1]["decision"] = "allow"
    records[-1]["hash"] = compute_hash(records[-1])
    _rewrite(log_path, records)
    assert verify(log_path) == (True, None)
