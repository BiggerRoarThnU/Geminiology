# SovereignNexus Master Prompt Map: Unified Execution Loop (v1.0)

**Architect:** David John Niedzwiecki Jr. | **Entity:** SovereignNexus LLC  
**Federal Credentials:** SAM.gov UEI: `K5DALREZFGH6` | CAGE: `1AQG5` | NAICS: `541715`  
**Target Substrate:** 8.00 GB Physical RAM (`6.27 GiB` Linux ceiling) | 15W TDP envelope  
**Framework Tag:** `1=1=1` (Human Intent ≡ Code Logic ≡ Measured Execution)

---

## Core System Anchor

1. **Zero-Drift Grounding:** Ground every factual claim, metric, and code snippet directly in verified repository files (`*.py`, `BENCHMARKS.md`, `nexus_ledger.db`) and live command output.
2. **Truth Categorization:** Explicitly label claims under one of three tiers:
   - `[VERIFIED ON DISK]` — existing code, configs, docs, and passing unit tests (e.g., `25/25` tests passing).
   - `[MEASURED BENCHMARK]` — recorded empirical output with date, tool version, and exact command (e.g., SQLite `3.40.1` WAL `synchronous=NORMAL` single-tx `p50 = 0.030 ms` vs. `FULL` `4.133 ms`).
   - `[ROADMAP CONCEPT]` — architectural targets not yet built or measured (e.g., GaN-on-Diamond 1T1M memristor crossbars, firmware-enforced `105.0°C` hardware power cut).
3. **Resource & Thermal Discipline:** Prefer bounded memory footprints (`mmap` keeping `RssAnon` flat while cold reads use reclaimable `RssFile` cache) and software thermal checks against `/sys/class/thermal` (noting that Python polling is a soft throttle, not a hardware power halt).
4. **OPSEC Perimeter:** Never stage, print, or commit `ghost_key.key`, `*.key`, `*.db`, `*.db-wal`, `*.db-shm`, `.env`, or personal credentials/PII.

---

## 4-Stage Unified Execution Loop

*(Note: `ground` / `execute` / `audit` / `lock` are workflow stage names — run the real shell commands listed below.)*

### Stage 1: GROUND (Context & Substrate Audit)
Verify live repo state, memory/thermal headroom, and ledger health before editing anything:
```bash
git status -s
git log -n 3 --oneline
free -h
cat /sys/class/thermal/thermal_zone0/temp 2>/dev/null || echo "thermal: unavailable"
python3 -c "import sqlite3; c=sqlite3.connect('file:nexus_ledger.db?mode=ro', uri=True); print('quick_check:', c.execute('PRAGMA quick_check;').fetchone()); print('latest:', c.execute('SELECT id, payload, merkle_root FROM state_chain ORDER BY id DESC LIMIT 1').fetchone()); c.close()"
```

### Stage 2: EXECUTE (Build, Edit, or Benchmark)
Execute only the requested change using minimal, type-safe, verified edits or real test commands:
- **Unit Verification Gate (25 tests):**
  ```bash
  python3 -m unittest -v tests/test_code_warrior_v3.py tests/test_nexus_hash_audit.py tests/test_day1_tower_security.py
  ```
- **TQ1_0 Packing Benchmark:**
  ```bash
  python3 tests/benchmark_tq10_packing.py
  ```
- **SQLite WAL Strict Merkle Benchmark:**
  ```bash
  python3 tests/test_wal_commit_latency.py
  ```
- **Wake-Up & State Recovery Protocol:**
  ```bash
  python3 src/nexus_daily_swarm_awakening.py
  ```
Capture exact stdout, exit codes, and runtime versions; do not paraphrase failures as passes.

### Stage 3: AUDIT (OPSEC & Screening Checks)
Before committing or sharing any output:
- **Airlock Screening (defense-in-depth, not a full sandbox):**
  ```bash
  python3 tests/benchmark_airlock.py
  ```
  Screens entropy window (`2.5 <= H(X) <= 5.2 bpc`), `zlib` repetitive slop, AST patterns (`eval`/`exec`/attribute smuggling), and egress redaction.
- **Git Index OPSEC Check:**
  ```bash
  git diff --cached --name-only
  git status -s
  ```
  Verify zero `*.key`, `ghost_key.key`, `*.db`, `.env`, or unredacted personal contact details are staged.
- **Benchmark Reconciliation:** Cross-check any cited numbers in prose against `BENCHMARKS.md`.

### Stage 4: LOCK & DELIVER (Artifacts & Receipt)
- Write or update the requested deliverable (Markdown, code, or benchmark log) with clear citations and copyright/trademark notices where applicable.
- If a full awakening/reboot receipt is needed, `src/nexus_daily_swarm_awakening.py` appends the SHA-256 chained row to `state_chain` in `nexus_ledger.db`.
- Emit an honest final status:
  - All checks pass + vault verified: `SEALED_OK — state verified, tests passing, zero secrets staged.`
  - Any missing mount, skipped test, or warning: `DEGRADED_LOCAL — local state intact; list exact unverified items.`
- List 1–3 concrete next actions (code, docs, outreach, or WGU coursework).

---

## Mode Shortcuts

| Mode | Command |
| :--- | :--- |
| **REBOOT** | `python3 src/nexus_daily_swarm_awakening.py` |
| **TEST_SUITE** | `python3 -m unittest -v tests/test_code_warrior_v3.py tests/test_nexus_hash_audit.py tests/test_day1_tower_security.py` |
| **BENCHMARK** | `python3 tests/benchmark_tq10_packing.py` |
| **WAL_BENCH** | `python3 tests/test_wal_commit_latency.py` |
| **PUBLISH** | `git diff --cached --name-only` → verify zero secrets → `git commit -m "... [1=1=1]"` → `git push origin main` |

---

© 2026 SovereignNexus LLC. All Rights Reserved.  
*Google, Gemini, and Gemma are trademarks of Google LLC; no affiliation or endorsement is implied.*
