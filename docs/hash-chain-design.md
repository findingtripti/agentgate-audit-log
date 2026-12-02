# Hash-Chain Design (Phase One proof of concept)

## Record format
Each line of the log file (`audit.jsonl`) is one JSON object:

| Field | Meaning |
|---|---|
| timestamp | UTC time of the event (ISO 8601) |
| request_id | unique id of the request |
| session_id | session the request belongs to |
| agent | agent that made the request |
| tool | tool the agent tried to use |
| decision | allow / deny / require_approval |
| reason | short explanation |
| prev_hash | hash of the previous record |
| hash | SHA-256 of this record |

## What is hashed
The hash covers every field of the record **except `hash` itself**. The fields
are serialised as JSON with sorted keys and no extra spaces, then hashed with
SHA-256. `prev_hash` is included, so each record is tied to the one before it.

## Genesis value
The first record has no predecessor, so its `prev_hash` is 64 zeros.

## Verification
`verify(path)` walks the log from the top. For every record it checks:
1. `prev_hash` equals the hash of the previous record (or the genesis value).
2. `hash` equals the hash recomputed from the record's content.

If either check fails, it returns `(False, index)` for the first bad record.
A line that is not valid JSON is also reported as a failure.
A record that is not a complete, newline-terminated JSON object is also reported as a failure.

## Known limitations (future work)
- **Deleting the last record(s)** is not detected, because nothing later
  points back to them. Fix: store the latest hash somewhere separate.
- **Edited and re-hashed last record** is not detected, because no later record points to it. Fix: store the latest hash somewhere separate or sign the records.
- **Concurrent writers** could read the same previous hash and break the chain.
  Fix: a file lock or a database transaction.
- **Speed:** `append` re-reads the whole file to find the last hash.
  Fix: cache the last hash or use PostgreSQL.
- Anyone with write access to the file could rewrite the **whole** chain
  consistently. Fix: sign records or anchor hashes outside the file.
