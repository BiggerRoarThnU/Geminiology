# SovereignNexus Substrate Benchmarks

## 1. Execution Latency
- **Routing Decision Pipeline:** 3.96–4.58 µs (microsecond execution).
- **Code Warrior v3 5-Gate Airlock (`tests/benchmark_airlock.py`):** 1.13–1.17 ms avg / payload (< 5.0 ms SLA; 100.0% detection accuracy across benchmark fixtures). Measured 2026-12-20: 1.1736 ms avg, 55.585 ms total suite time, 47.74 ms synchronous WAL commit.
- **Single-File CLI Airlock Scan (`src/code_warrior_v3.py`):**
  - `src/nexus_hash_audit_log.py`: `[ +1 ] CLEAN_VERIFIED` (15.476 ms, entropy 4.482)
  - `src/nexus_pipeline_audit.py`: `[ +1 ] CLEAN_VERIFIED` (9.840 ms, entropy 4.627)
- **Holographic Projection:** < 10 ms.
- **Ledger Verification:** < 5 ms.

## 2. Verification Test Gates (Measured 2026-12-20)
- `python3 -m unittest -v tests/test_code_warrior_v3.py tests/test_nexus_hash_audit.py`: **20/20 passed in 0.710 s** (9 airlock/AST tests including `re.compile` regression guard + 11 rotating hash-chain/HMAC/witness/dry-run tests).
- `python3 src/nexus_pipeline_audit.py --log-dir /tmp/nexus_audit_demo --checkpoint /tmp/nexus_audit_demo/checkpoint.json --dry-run`: **exit 0** (zero disk writes).

## 3. Gate Metrics
- **Code Warrior v3 Shannon Entropy Window:** `2.5 <= H(X) <= 5.2` bits/char.
- **Spectral Coherence Threshold (Y):** 0.40 (quarantine activated above this ceiling).
- **Legacy Shannon Entropy Threshold (Z):** 0.20 bits/char (dynamically lowered for < 15 char axioms).
- **Hopfield Phase Alignment Floor:** 0.15 coherence.

## 4. Memory Accounting Note
Zero-copy POSIX `mmap()` paging holds **anonymous user-space heap expansion at 0.00 KB** while mapping NVMe/SSD sectors through the reclaimable Linux kernel page cache (`RssFile`).

## 5. Cryptographic State Fixity
Context and audit states are anchored via append-only SQLite Write-Ahead Logging (WAL) chains and monthly rotating JSONL segments (`audit_YYYY_MM.jsonl`) sealed with SHA-256 entry hashes, optional `HMAC-SHA256` checkpoints, and external `FileWitnessAnchor` monotonic checks.
