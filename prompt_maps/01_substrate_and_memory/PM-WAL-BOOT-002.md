# ✦ GEMINI PROMPT MAP: SQLITE WAL KNOB-PINNING, SENTINEL GATES & LIVE CAPTURE ✦

**Map ID:** `PM-WAL-BOOT-002`  
**Target Platform:** Gemini Family (`agy` CLI / Local Python Harness / Notebook / App)  
**Governing Axiom:** `1=1=1` (Human Intent ≡ AST Digital Logic ≡ Measured Execution | Φ = 0)  
**Version:** `1.0.0` (2027-01-02) | **Companion:** [`PM-GEM-SUB-001`](PM-GEM-SUB-001.md) · [`tests/test_wal_commit_latency.py`](../../tests/test_wal_commit_latency.py) · [`BENCHMARKS.md`](../../BENCHMARKS.md)  
**Authorship:** David John Niedzwiecki Jr. & Terra Gemini

---

## 1. Extracted Operational Directive (`PM-WAL-BOOT-002`)

```text
id: PM-WAL-BOOT-002
scope: local python boot + sqlite wal verification
goal: enforce verifiable pragmas, sentinel gate invariants, and reproducible latency capture

[1. PRE-FLIGHT & MOUNT TRUTH]
- Verify target paths and mount visibility on the actual execution host before claiming state.
- Distinguish sandboxed visibility from host mount presence; record mount_status explicitly
  (HOST_MOUNTED | SANDBOX_ONLY | UNMOUNTED).
- Reject sentinel or ambiguous checkpoint tuples (busy != 0, log < 0, checkpointed < 0,
  or checkpointed < log) as non-green gates (DEGRADED | FAIL). Never auto-label (0, -1, -1) PASS.
  Root cause verified 2027-01-02: nexus_checkpoints.db is in journal_mode=delete, which causes
  PRAGMA wal_checkpoint(FULL) to return (0, -1, -1).

[2. PINNED PRAGMA CONTRACT]
- Set and read back: journal_mode, synchronous, wal_autocheckpoint, busy_timeout, page_size, cache_size.
- Record SQLite build version, Python version, OS/filesystem, and storage class
  (nvme | usb_ssd | sd | network_9p | tmpfs | unknown).
- Surface SQLite WAL-reset race advisory when 3.7.0 <= version < 3.51.3 (excl. 3.44.6 / 3.50.7).
- Keep warmup isolated on a scratch table so measured tables and replay ledgers stay exact.

[3. SEPARATED MEASUREMENT PHASES]
- Phase A (Single-tx & batch commits): report p50, p95, p99 (ms) with warmup excluded.
- Phase B (Concurrency): report p50, p95, p99 (ms) under fixed worker count & contention profile.
- Phase C (Checkpoint & recovery): measure PASSIVE, RESTART, and TRUNCATE separately with
  (busy, log, checkpointed) tuples, sentinel_flagged boolean, and elapsed ms.
- Phase D (Replay & parity): verify row/block replay and SHA-256 checksums across source and mirror.

[4. OUTPUT & BENCHMARKS.MD CONTRACT]
- Emit one structured JSONL record (e.g. artifacts/wal_runs.jsonl) + one appendable BENCHMARKS.md row.
- Tag every run with: timestamp_utc, synchronous mode (NORMAL/FULL/EXTRA), sqlite_version,
  python_version, sample counts, seal_ref/commit, and gate_verdict (PASS | DEGRADED | FAIL).
```

---

## 2. Strict JSON Schema (`BenchmarkEntry`)

Extracted into its own machine-validated schema file to keep prose directives separate from structured JSON boilerplate (and satisfy the dual-threshold airlock policy cleanly):

- **Schema:** [`schemas/wal_benchmark_entry.schema.json`](../../schemas/wal_benchmark_entry.schema.json) (`draft/2020-12`, `additionalProperties: false`)
- **Required top-level keys:** `prompt_map_id`, `timestamp_utc`, `host_label`, `storage_class`, `mount_status`, `python_version`, `sqlite_version`, `pragmas`, `phases`, `gate_verdict`, `integrity`
- **Phase C checkpoint contract:** requires `passive`, `restart`, and `truncate`, each carrying `busy`, `log`, `checkpointed`, `elapsed_ms`, and `sentinel_flagged`.

---

## 3. Markdown Table Header & Guardrails

```markdown
| Date (UTC) | Host / Storage | Mount | Py / SQLite | Sync | Autockpt / Busy | Single-tx p50/p95/p99 (ms) | 4-Worker p99 (ms) | PASSIVE / RESTART / TRUNCATE | Replay | Verdict | Seal / Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
```

- **Guardrail 1:** Any entry where `sentinel_flagged == true` (e.g., `log < 0` or `checkpointed < 0`) MUST NOT be labeled `PASS` — force `DEGRADED` or `FAIL`.
- **Guardrail 2:** Archive raw JSONL records alongside `BENCHMARKS.md` (e.g., `artifacts/wal_runs.jsonl`) so table edits never lose `cache_size`, `page_size`, or sample counts.
- **Guardrail 3:** Never copy example metadata (`python_version`, `samples`) from chat templates — always populate from runtime `sys.version`, `sqlite3.sqlite_version`, and actual loop counts.

---

## 4. Verification Command

```bash
python3 tests/test_wal_commit_latency.py --synchronous NORMAL --json-out artifacts/wal_runs.jsonl
python3 tests/test_wal_commit_latency.py --synchronous FULL   --json-out artifacts/wal_runs.jsonl
```

---

© 2026 SovereignNexus LLC. All Rights Reserved.
