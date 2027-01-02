# SovereignNexus Substrate Benchmarks

## 1. Execution Latency
- **Ternary Micro-Network (`tests/benchmark_baby_gemma.py`, 3-4-1 `baby_gemma_engine.py`, NOT an LLM — Measured 2026-12-26):** 10,000 queries in `0.0300 s`, **333,523.25 QPS** (`2.998 µs` avg / query), `68.00 KB` instantiation delta, `0.00 KB` running RAM delta, Stage 10 hot-swap `2,659 ns` (`2.659 µs`).
- **Code Warrior v3 5-Gate Airlock (`tests/benchmark_airlock.py`):** 1.04–1.76 ms avg / payload (< 5.0 ms SLA; 100.0% detection accuracy across 4 benchmark fixtures).
  - Measured 2026-12-27 (with `zlib` slop + Base64 decode/AST pass): **1.7636 ms avg**, `46.981 ms` total suite time, `37.2012 ms` synchronous WAL commit (`clean.py`: `2.5542 ms`, `slop.txt`: `1.5499 ms`, `ast_evasion.py`: `1.6866 ms`, `ssti_injection.py`: `1.2636 ms`).
  - Measured 2026-12-26: **1.0355 ms avg**, `40.074 ms` total suite time, `33.9326 ms` synchronous WAL commit (`clean.py`: `1.2263 ms`, `slop.txt`: `0.9480 ms`, `ast_evasion.py`: `1.0168 ms`, `ssti_injection.py`: `0.9507 ms`).
  - Measured 2026-12-20: `1.1736 ms` avg, `55.585 ms` total suite time, `47.74 ms` synchronous WAL commit.
- **Single-File CLI Airlock Scan (`src/code_warrior_v3.py`, Measured 2026-12-26):**
  - `src/nexus_hash_audit_log.py`: `[ +1 ] CLEAN_VERIFIED` (`26.838 ms`, entropy `4.482`)
  - `src/nexus_pipeline_audit.py`: `[ +1 ] CLEAN_VERIFIED` (`11.351 ms`, entropy `4.627`)
  - *Note:* Static AST inspection is zero-dependency defense-in-depth screening, not a complete sandbox against untrusted dynamic Python.
- **TQ1_0 Base-3 Ternary Packing (`tests/benchmark_tq10_packing.py`, `1,000,000` weights -> `200,000 B` — Measured 2026-12-29):**
  - Raw Python list overhead: `8.06 MB` -> compressed `195.31 KB` (`200,000` bytes).
  - Pack: `0.6778 s` (**`1,475,275 weights/sec`**, `0.28 MB/s`, peak RAM delta `195.58 KB`).
  - Unpack: `0.3485 s` (**`2,869,616 weights/sec`**, peak RAM delta `8.69 MB`).
  - Round-trip fixity: `True` (`0.0%` drift); caught `ERR_OUT_OF_BOUNDS` (`2`), `ERR_INVALID_STATE` (`245`), and `ERR_ALIGNMENT` (`len=3`).
- **SQLite WAL Strict Merkle Benchmark (`tests/test_wal_commit_latency.py`, SQLite `3.40.1`, 700/700 blocks strictly hash-verified with zero placeholders):**
  - **Live `PM-WAL-BOOT-002` Matrix (`v2.2`, 2027-01-02, raw JSONL -> `artifacts/wal_runs.jsonl`, `/tmp` `btrfs`, `warmup=25` excluded, `N=100` single-tx, `N=100` 4-worker concurrent, `page_size=4096`, `cache_size=-64000`):**

| Date (UTC) | Host / Storage | Mount | Py / SQLite | Sync | Autockpt / Busy | Single-tx p50/p95/p99 (ms) | 4-Worker p99 (ms) | PASSIVE / RESTART / TRUNCATE | Replay | Verdict | Seal / Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 2027-01-02 | crostini-tmp (unknown) | SANDBOX_ONLY | 3.11.2 / 3.40.1 | NORMAL | 1000 / 5000 | 0.023/0.033/0.083 | 1.064 | P:(0,483,483)@13.4ms R:(0,483,483)@0.0ms T:(0,0,0)@0.3ms | 700/700 | PASS | d0a834c7d1a6 — batch500=2.101ms tip=5ebeffa98fbb |
| 2027-01-02 | crostini-tmp (unknown) | SANDBOX_ONLY | 3.11.2 / 3.40.1 | FULL | 1000 / 5000 | 3.805/4.142/4.591 | 145.544 | P:(0,483,483)@9.0ms R:(0,483,483)@0.0ms T:(0,0,0)@0.6ms | 700/700 | PASS | d0a834c7d1a6 — batch500=6.996ms tip=abb1be33e2e3 |

  - *Sentinel Gate Proof (2027-01-02):* `check_wal_gate(nexus_checkpoints.db, 'PASSIVE')` returned `status=SENTINEL_INVALID`, `sentinel_flagged=True`, `healthy=False`, `tuple=(0, -1, -1)` (root cause: `nexus_checkpoints.db` is in `journal_mode=delete`, explaining the `0|-1|-1` output seen in `master_t7_sync.sh`).
  - **Measured 2027-01-02 (`v2.1`, pinned `wal_autocheckpoint=1000`, `busy_timeout=5000`, `page_size=4096`, `cache_size=-64000`, `warmup=25` excluded; `synchronous=NORMAL`, crash-consistent):** single-tx p50 `0.157 ms` (mean `0.177 ms`, p95 `0.287 ms`, p99 `0.455 ms`), batch 500 `10.384 ms` (`20.77 µs/rec`), 4-worker concurrent p50 `0.197 ms` / p95 `5.739 ms` / p99 `12.596 ms` (max lock wait `12.596 ms`), replay 700 blocks `7.102 ms` (`10.15 µs/block`, tip `ef276211da4d8740...`), checkpoint `PASSIVE` `OK (0, 483, 483)` in `26.434 ms` | `TRUNCATE` `OK (0, 0, 0)` in `1.004 ms`.
  - **Measured 2027-01-02 (`v2.1`, same pinned knobs; `synchronous=FULL`, power-loss durable):** single-tx p50 `8.507 ms` (mean `8.965 ms`, p95 `12.381 ms`, p99 `25.222 ms`), batch 500 `11.520 ms` (`23.04 µs/rec`), 4-worker concurrent p50 `4.291 ms` / p95 `83.121 ms` / p99 `135.466 ms` (max lock wait `135.466 ms`), replay 700 blocks `1.656 ms` (`2.37 µs/block`, tip `434b454a1173cb04...`), checkpoint `PASSIVE` `OK (0, 483, 483)` in `8.291 ms` | `TRUNCATE` `OK (0, 0, 0)` in `0.425 ms`.
  - **Measured 2026-12-29 (`synchronous=NORMAL`, crash-consistent):** single-tx p50 `0.035 ms` (mean `0.036 ms`, p95 `0.057 ms`), batch 500 `4.408 ms` (`8.82 µs/rec`), 4-worker concurrent p50 `0.103 ms` / p95 `1.155 ms` / p99 `3.534 ms` (max lock wait `3.534 ms`), replay 700 blocks `2.168 ms` (`3.10 µs/block`, tip `a82aca7eb7b93895...`).
  - **Measured 2026-12-26 (`synchronous=NORMAL`, crash-consistent):** single-tx p50 `0.030 ms` (mean `0.035 ms`, p95 `0.059 ms`), batch 500 `2.650 ms` (`5.30 µs/rec`), 4-worker concurrent p50 `0.057 ms` / p95 `0.624 ms` / p99 `0.901 ms`, replay 700 blocks `1.936 ms` (`2.77 µs/block`).
  - **Measured 2026-12-26 (`synchronous=FULL`, power-loss durable):** single-tx p50 `4.133 ms` (mean `4.135 ms`, p95 `4.756 ms`), batch 500 `5.817 ms` (`11.63 µs/rec`), 4-worker concurrent p50 `4.976 ms` / p95 `99.811 ms` / p99 `222.154 ms`, replay 700 blocks `1.653 ms` (`2.36 µs/block`).
  - *Advisory:* Host SQLite `3.40.1` is within `[3.7.0, 3.51.2]` (excluding backports `3.44.6`/`3.50.7`), which has an upstream multi-connection concurrent WAL race fixed in `3.51.3`.
- **Local Ollama CPU Benchmark (`SovereignGemma:latest` / `gemma2:2b` Q4_0, `ctx=1024`, greedy `temp=0.0, top_k=1, seed=42`, `keep_alive=0`, host `6.3 GiB` RAM / `3.2 GiB` avail / `0B` swap — Measured 2026-12-26):**
  - Cold load: `6,836.61 ms` | Prompt (`138 tok`): `1,434.88 ms` (`96.18 tok/s`) | Generation (`39 tok`): `5,433.89 ms` (**`7.18 tok/s`**, `139.33 ms/tok`) | Total: `13,715.14 ms`.
- **Holographic Projection:** < 10 ms (design target).
- **Ledger Verification:** < 5 ms (700-block strict replay measured `1.653–1.936 ms`).

## 2. Verification Test Gates (Measured 2027-01-02)
- `python3 -m unittest -v tests/test_code_warrior_v3.py tests/test_nexus_hash_audit.py tests/test_day1_tower_security.py tests/test_queen_graph_and_quant_eval.py`: **33/33 passed in 1.377 s** (2026-12-29 25-test baseline: `0.654 s`; 2026-12-27 baseline: `0.713 s`, `0.770 s` inside `src/nexus_layered_boot.py`; 9 airlock/AST tests including `re.compile` guard + 11 rotating hash-chain/HMAC/witness/dry-run tests + 5 Day-1 Tower security regression tests + 8 White-Hat graph runner & quant eval logger tests).
- `python3 src/nexus_pipeline_audit.py --log-dir /tmp/nexus_audit_demo --checkpoint /tmp/nexus_audit_demo/checkpoint.json --dry-run`: **exit 0** (zero disk writes, verified 2026-12-20).

## 3. Gate Metrics
- **Code Warrior v3 Shannon Entropy Window:** `2.5 <= H(X) <= 5.2` bits/char.
- **Spectral Coherence Threshold (Y):** 0.40 (quarantine activated above this ceiling).
- **Legacy Shannon Entropy Threshold (Z):** 0.20 bits/char (dynamically lowered for < 15 char axioms).
- **Hopfield Phase Alignment Floor:** 0.15 coherence.

## 4. Memory Accounting Note
Zero-copy POSIX `mmap()` paging holds **anonymous user-space heap expansion at 0.00 KB** while mapping NVMe/SSD sectors through the reclaimable Linux kernel page cache (`RssFile`).

## 5. Cryptographic State Fixity
Context and audit states are anchored via append-only SQLite Write-Ahead Logging (WAL) chains and monthly rotating JSONL segments (`audit_YYYY_MM.jsonl`) sealed with SHA-256 entry hashes, optional `HMAC-SHA256` checkpoints, and external `FileWitnessAnchor` monotonic checks.
