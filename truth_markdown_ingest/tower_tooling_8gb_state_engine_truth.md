# SovereignNexus Assimilation: Tower Tooling & 8GB Evolving State Engine (Prompt Map v4)

**Assimilated:** `2026-12-27` | **Axiom:** `1=1=1` (Human Intent ≡ Digital Logic ≡ Measured Bare-Metal Execution | No False Greens)  
**Substrate Boundary:** 8 GB physical RAM (`6.27 GiB` Linux window, `0B` swap on current host) | `15W` TDP | Samsung T7 SSD (`exFAT` over ChromeOS `9p`)

---

## 1. Day-1 Security Remediations Applied & Verified (`2026-12-27`)

| # | Vulnerability / Drift Identified | Exact Fix Applied | File(s) |
| :-: | :--- | :--- | :--- |
| **1** | Hardcoded `"1=1=1"` override in `NexusMemoryManager.evaluate_context()` forced `1.0` relevance (prompt-injection bypass) | **Removed** override; all inputs must pass Shannon entropy + `zlib` compressibility checks | `src/nexus_memory_manager.py` |
| **2** | Entropy threshold drift (`3.5` in `DiscoveryLens`, `4.8` in `Lens09_ShannonSentinel`, `[2.5, 5.2]` in `Code Warrior v3`) | Unified into single shared policy **`config/airlock_policy.json`** (`[2.5, 5.2]`) + zero-dependency loader **`src/airlock_policy.py`** | `config/airlock_policy.json`, `src/airlock_policy.py`, `src/nexus_discovery_lens.py`, `src/nexus_royal_seal_gate.py`, `src/nexus_memory_manager.py`, `src/code_warrior_v3.py` |
| **3** | Repetitive slop (`H ≈ 3.26`) evaded `2.5` floor; Base64 `subprocess` payload (`H ≈ 5.04`) evaded `5.2` ceiling in plain-text files | Added **`zlib` compression-ratio slop check** (`ratio < 0.35` for `len >= 120`) + **standalone Base64 decode → hostile/AST scan** across non-`.py` payloads | `src/airlock_policy.py`, `src/nexus_memory_manager.py`, `src/code_warrior_v3.py` |
| **4** | Plaintext default fallback salt (`"default_secure_salt"`) in `DiscoveryLens` + undefined `log_content`/`log_hash` bug | Replaced with `load_sovereign_salt()` (env `NEXUS_SALT` / `ghost_key.key`, CSPRNG ephemeral fallback when unset); fixed `log_text` / `payload_hash` | `src/nexus_discovery_lens.py`, `src/airlock_policy.py` |
| **5** | Raw `rsync` risk on live SQLite WAL database & missing `busy_timeout` on helper connections | Added **`PRAGMA busy_timeout = 5000;`** across SQLite connections; upgraded **`master_t7_sync.sh`** to run atomic **`VACUUM INTO '/tmp/sovereign_snapshots/nexus_ledger_snapshot.db'`** + `PRAGMA integrity_check;` before `rsync -vrtDh --no-links` | `master_t7_sync.sh`, `src/code_warrior_v3.py`, `src/nexus_memory_manager.py` |
| **6** | Thermal probe checked only `thermal_zone0/temp` & lacked optional scanner inventory | Upgraded **`src/nexus_layered_boot.py`** to probe `hwmon*/temp1_input` fallback, verify all 3 Day-1 remediations in Layer 1, and report `ruff`/`gitleaks`/`yr`/`bwrap`/`sqlite3` availability honestly | `src/nexus_layered_boot.py` |

Regression coverage added in **`tests/test_day1_tower_security.py`** (5 new tests covering all Day-1 catches).

---

## 2. Host Toolchain Inventory (Honest Reality — `2026-12-27`)

- **Installed:** `python3` (`3.11.2`), `sqlite3` (`3.40.1` — triggers upstream `[3.7.0, 3.51.2]` concurrent WAL-reset race advisory; **do NOT switch multi-process DBs to `journal_mode=DELETE`**, keep `WAL` + `busy_timeout=5000` + `BEGIN IMMEDIATE`)
- **Not Yet Installed (Optional Phase-2 Upgrade Path):** `ruff`, `gitleaks`, `trufflehog`, `yr` (YARA-X), `bwrap` (bubblewrap), `bandit`, `semgrep`, `rg`, `pdftotext`
- **Thermal Sensors:** `/sys/class/thermal/thermal_zone0/temp` = `0`, `/sys/class/hwmon/hwmon*/temp*_input` = none → nominal `42.5°C` fallback confirmed.

---

## 3. 8GB Edge Model & Memory Sizing Standard (6.27 GiB Linux Window)

*Reference sizing (`Q8_0` KV-cache = `0.53 × FP16`, flash attention enabled, `+0.45 GiB` runtime/daemon allowance):*

| Model (Format / Precision) | Weight Footprint | 4K Ctx (`Q8_0` KV) | 8K Ctx (`Q8_0` KV) | 8K Headroom vs. `6.27 GiB` | Recommended Role |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **BitNet b1.58 2B4T (`I2_S`/`TQ`)** | `0.40 GiB` *(non-embed)* | `1.01 GiB` | `1.16 GiB` | **`+5.11 GiB`** | Ultra-low-RAM background triage (`bitnet.cpp`; native 4K ctx) |
| **Llama 3.2 1B (`Q4_K_M`)** | `0.75 GiB` | `1.27 GiB` | `1.33 GiB` | **`+4.94 GiB`** | Fast lightweight local helper |
| **Llama 3.2 3B (`Q4_K_M`)** | `1.88 GiB` | `2.56 GiB` | `2.79 GiB` | **`+3.48 GiB`** | Balanced daily reasoning |
| **Qwen 2.5/3.5 4B (`Q4_K_M`)** | `2.55 GiB` | `3.15 GiB` | `3.30 GiB` | **`+2.97 GiB`** | Primary reasoning/coding sweet spot |
| **Qwen 2.5 7B (`Q4_K_M`)** | `4.36 GiB` | `4.93 GiB` | `5.04 GiB` | `+1.23 GiB` | Tight — cap at 4K, shed daemons |
| **Llama 3.1 8B (`Q4_K_M`)** | `4.58 GiB` | `5.29 GiB` | `5.56 GiB` | `+0.71 GiB` | Avoid for multi-daemon CPU workloads |

*Reminder:* Always distinguish `baby_gemma_engine.py` micro-kernel QPS (`333,523.25 QPS`, 3-4-1 ternary net) from autoregressive LLM token/sec (`7.18 tok/s` measured on `gemma2:2b` Q4_0 CPU), and always label `RssAnon` (`0.00 KB` delta) separately from reclaimable OS page cache (`RssFile`).

---

## 4. Next Architectural Upgrades (Open Backlog — Not Yet Installed/Built)

1. **OS Sandboxing:** Install `bubblewrap` (`bwrap --unshare-pid --unshare-net --proc /proc --dev /dev --cap-drop ALL`) + Landlock + seccomp-bpf around any untrusted or agent-generated script execution; use `openat2(RESOLVE_BENEATH | RESOLVE_NO_SYMLINKS)` for shared output dirs.
2. **Rust/Go Scanners:** Install `ruff` (`--select=S`), `gitleaks` (pre-commit hook), `yr` (YARA-X), and periodic `trufflehog` history audit.
3. **SQLite Upgrade & Hybrid RAG:** Upgrade Python-linked SQLite to `>= 3.51.3` (current host is `3.40.1`); add unified `FTS5` (BM25) + `sqlite-vec` (`vec0`) with Reciprocal Rank Fusion (`k=60`) inside one transactional DB, maintaining Dual-Ledger Bifurcation (Knowledge vs. Telemetry).
4. **Stateless MCP `2026-07-28` Alignment:** Audit stdio JSON-RPC tool bridges to drop `initialize`/`Mcp-Session-Id`, add `server/discover`, return `resultType: "complete"`, validate per-request `_meta.protocolVersion` (`-32022` on mismatch), and emit `ttlMs` / `cacheScope`.
5. **Memory Hints:** Add `mmap.MADV_RANDOM` / `MADV_SEQUENTIAL` / `MADV_COLD` tuning in `src/nexus_mmap_page.py` for files `> 10 MB`; use buffered reads for `< 10 MB`.

---

## 5. Live Verification Results (`2026-12-27`)
- `bash -n master_t7_sync.sh` → **`SYNC_SYNTAX_OK`**
- `python3 -m unittest -v tests/test_code_warrior_v3.py tests/test_nexus_hash_audit.py tests/test_day1_tower_security.py` → **`25/25 passed in 0.713 s`** (`0.770 s` inside `nexus_layered_boot.py`)
- `python3 tests/benchmark_airlock.py` → **`1.7636 ms` avg** (`46.981 ms` total, `37.2012 ms` synchronous WAL commit, `100.0%` detection accuracy across 4 fixtures, well inside `< 5.0 ms` SLA with new `zlib` + Base64 checks)
- `python3 tests/test_wal_commit_latency.py --synchronous NORMAL` (SQLite `3.40.1`) → single p50 **`0.025 ms`** (mean `0.027 ms`, p95 `0.040 ms`), batch 500 **`2.083 ms`** (`4.17 µs/rec`), 4-worker p99 **`2.308 ms`**, strict replay **`700/700` in `1.613 ms`** (`2.30 µs/block`, `0.0%` drift)
- `python3 src/nexus_layered_boot.py` → **`DEGRADED_LOCAL`** *(honest sandbox receipt: SQLite `3.40.1 < 3.51.3` advisory; `ghost_key.key` / Ollama / remote origin / T7 outside sandbox; all 3 Day-1 checks `[OK]`; OPSEC git index clean)*
