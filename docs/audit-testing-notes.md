# Audit Testing Notes (Phase One)

## Module Tested:
Audit log for AgentGate: event schema, append-only  logger, hash chain, verification.

All data used in tests is mock data.

## How the tests were run
- Command: `python -m pytest -v` run from the project root folder.
- Environment: Python 3.12.10, pytest 9.2.0, Windows
- Test isolation: Each test writes to a fresh temporary log file ( using pytest's `tmp_path`), so no real data is created or changed.

## Results

### Test run 1 (initial version)

16 tests were run.All the 16 passed and none failed.
While testing, one issue was found with the `append` function (see Issue 2 below).

### Test run 2 (after the fix)
After the fix for Issue 2, 2 new tests were added. 18 tests were run. All 18 passed.

Both runs used: Python 3.12.10, pytest 9.2.0, Windows.


## Test cases

### tests/audit/test_log.py (recording and retrieval)
| Test | What it checks | Result |
|---|---|---|
| test_record_and_retrieve_one_event |An event that is written to the log can be read back with the same values  | Pass |
| test_events_keep_their_order | Three events are returned in the same order in which they were written | Pass |
| test_record_has_all_required_fields | timestamp, agent, tool, decision, prev_hash, hash, request_id, session_id are all filled | Pass |
| test_read_all_on_missing_file_returns_empty | Reading a log that does not exist gives an empty list | Pass |
| test_append_never_removes_old_records | After a second append, the first record is unchanged | Pass |
| test_invalid_decision_is_rejected | A decision other than allow / deny / require_approval raises ValueError | Pass |

### tests/audit/test_chain.py (hash chain and verification)
| Test | What it checks | Result |
|---|---|---|
| test_first_record_uses_genesis_hash | First record's prev_hash is 64 zeros | Pass |
| test_chain_links_records | Each record's prev_hash matches the hash of the record before it | Pass |
| test_stored_hash_matches_recomputed_hash |The stored hash is the same as a freshly calculated SHA-256 of the record | Pass |
| test_empty_log_is_valid | An empty log verifies as valid | Pass |
| test_clean_log_passes_verification | A log of 5 untouched records verifies as valid | Pass |
| test_edited_field_is_detected | Changing a decision in one record makes verification fail at that record| Pass |
| test_deleted_middle_record_is_detected | Removing a middle record makes verification fail | Pass |
| test_reordered_records_are_detected | Swapping two records makes verify fail | Pass |
| test_corrupted_line_is_detected | A non-JSON line makes verify return False | Pass |
| test_append_refuses_corrupted_log | Append stops with CorruptedLogError when the log has an invalid line, and nothing is written | Pass (added in run 2) |
| test_append_refuses_tampered_log | Append stops with CorruptedLogError when an earlier record was edited | Pass (added in run 2) |
| test_deleting_last_record_is_NOT_detected | Confirms a known limitation: removing the last record is not detected| Pass (limitation confirmed) |

## Issues found during testing

1. **Deleting the last record is not detected.** Confirmed by test. The shorter log still verifies as valid because nothing later points back to the removed record. *Future work:* store the latest hash somewhere separate.
2. **`append` crashes on a corrupted log (fixed).** 

*Found:* After run 1, I checked manually what happens if the log file contains an invalid line. Calling `append` raised a raw `JSONDecodeError`, while `verify` handled the same situation correctly.
*Fix:* `append` now verifies the existing log before writing. If the log is corrupted or tampered, it raises a clear `CorruptedLogError` and writes nothing.
*Check:* Two new automated tests were added (`test_append_refuses_corrupted_log` and `test_append_refuses_tampered_log`). Run 2 passed with all 18 tests.

## Known limitations that were NOT tested
The following points come from reading the code. They were not tested in this phase.

- **Concurrent writers.** If two writers append at the same time ,both may read the same previous hash and break the chain.
- **Performance.** `append` reads the whole file each time to find the last hash,and now also verifies the whole log before writing. This will become slow for large logs.
- **Whole-chain rewrite.** A person with access to the file could rewrite every record and recalculate every hash. The hash chain alone cannot prevent this.
## Not covered in this phase
- PostgreSQL storage (optional in the brief; a JSONL file was used instead).
- Integration with the gateway, policy, provenance and approval modules (planned after Phase One).
