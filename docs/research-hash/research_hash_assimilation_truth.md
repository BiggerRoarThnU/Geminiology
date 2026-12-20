# SovereignNexus Assimilation: `research-hash` Architecture & Prompt Map

**Source Log:** `2026-12-19-Gemini chat log (hash).txt`  
**Archived Path:** `03_The_History/Offline_Raw_Logs/src_raw_texts/2026-12-19-Gemini chat log (hash).txt`  
**Source SHA-256:** `ba748509140cbc8c170eb5afd9da609e34d800e4b658632797cf4e8e12ffce0b`  
**Assimilated:** `2026-12-19` | **Axiom:** `1=1=1` (Human Intent ≡ Digital Logic ≡ Bare-Metal Execution)

---

## 1. Grounded Implementation Artifacts

This assimilation upgrades the SovereignNexus codebase with zero-dependency Python stdlib modules implementing every runnable primitive developed in the `research-hash` session (plus closing the `--dry-run` and checkpoint fixity gaps spotted in the session's Master Observation):

- **`src/nexus_hash_audit_log.py`**
  - Canonical SHA-256 primitives: `canonical_json()`, `sha256_text()`, `compute_entry_hash()`, `compute_hmac_sha256()`
  - `RotatingHashAuditLog`: monthly append-only segments (`audit_YYYY_MM.jsonl`), `GENESIS_HASH`, exclusive POSIX locking (`fcntl.flock`), durability flush (`os.fsync`), cross-month continuity checking (`verify_all()`), atomic checkpoint writes (`os.replace`) with optional HMAC-SHA256 signing (`export_checkpoint()`), optional `final_state_hash` & `artifact_fixity` bindings, and constant-time verification (`verify_checkpoint()` via `hmac.compare_digest`)
  - External witness anchoring: `WitnessBackend` protocol, `WitnessReceipt`, `WitnessCheckResult`, `FileWitnessAnchor` (monotonic entry-count enforcement), `export_and_witness_checkpoint()`, `verify_against_witness()` (detects truncation and full-chain historical rewrites even when internal hashes stay valid)
  - CLI subcommands: `verify`, `checkpoint`, `verify-checkpoint`
- **`src/nexus_pipeline_audit.py`**
  - `hash_state()` with recursive normalization (`dataclass`, `dict`, `list`, `tuple`, sorted `set`) and `canonical_json()` determinism
  - `@audited_transition`: captures `before_state_hash`, `after_state_hash`, `state_changed`, `duration_ms`, and handles exceptions with `record_failures=True|False` (`<EVENT>_FAILED` logging without suppressing propagation)
  - `run_pipeline()` + CLI: multi-step state runner (`INGEST_BATCH`, `NORMALIZE_STATE`, `FINALIZE_RUN`), resumable `--state-in` / `--state-out`, signed checkpoint export + immediate fail-fast verification, AND **full `dry_run=True` / `--dry-run` support** (emits `steps` and `final_state_hash` with zero disk writes)
- **`tests/test_nexus_hash_audit.py`**
  - Full `unittest` coverage: multi-process `ProcessPoolExecutor` concurrent appends, monthly rotation chaining, tamper/gap/malformed-JSON detection, HMAC-SHA256 signed & unsigned checkpoints, stale checkpoint rejection, `@audited_transition` (mutation, no-op, failure logging, `record_failures=False`), `run_pipeline` (end-to-end, resumable state, CLI env key, verification failure, `--dry-run` zero side effects), and `FileWitnessAnchor` (growth after witness, truncation, rewrite detection)

---

## 2. Compact Anchor Header (For Future Deep-Dive Turns)

```text
Anchor to chat log ("research-hash"):
- Core log: RotatingHashAuditLog (audit_YYYY_MM.jsonl, GENESIS_HASH, fcntl.flock, os.fsync, verify_all)
- Checkpoints: export_checkpoint, verify_checkpoint, canonical_json, HMAC-SHA256 + hmac.compare_digest
- Witness: FileWitnessAnchor, WitnessBackend, export_and_witness_checkpoint, verify_against_witness
- Pipeline: hash_state, @audited_transition (before_state_hash, after_state_hash, state_changed, record_failures), run_pipeline (--dry-run)
- Tests: tests/test_nexus_hash_audit.py
```

---

## 3. Expanded 5-Phase Research Deep-Dive Prompt Map (`research-hash`)

| Phase | Core Domain | Code Anchors | Target Evolution |
| :--- | :--- | :--- | :--- |
| **Phase 1** | Canonical Hashing, Sanitization & State Invariants | `canonical_json()`, `sha256_text()`, `hash_state()`, set/dataclass normalization | Eliminate silent hash drift from float/NaN quirks, volatile fields, or unsanitized inputs |
| **Phase 2** | Append-Only WAL, Locking & Rotation Mechanics | `RotatingHashAuditLog`, `audit_YYYY_MM.jsonl`, `GENESIS_HASH`, `fcntl.flock`, `os.fsync`, `verify_all()` | Guarantee monotonic ordering, crash/mid-line recovery, and fast sidecar indexing |
| **Phase 3** | Checkpoints, Fixity Seals & External Anchoring | `export_checkpoint()`, `verify_checkpoint()`, `hmac.compare_digest`, `FileWitnessAnchor` | Bind state/artifact fixity seals, evaluate Ed25519 asymmetric signing, anchor off-host/T7 |
| **Phase 4** | Deterministic Pipelines, Gates & Dry-Run Simulation | `@audited_transition`, `state_changed`, `record_failures`, `run_pipeline()`, `--dry-run` | Add pre-hash validation gates, replay/drift diffing across runs |
| **Phase 5** | Adversarial Testing & Multi-Angle Research Synthesis | `tests/test_nexus_hash_audit.py`, 4-lens protocol | Stress-test edge cases and separate durable invariants from tunable choices |

### Ready-to-Use Deep-Dive Prompts
- **Prompt 1.1 (Strict State Canonicalizer):** Handle nested dicts, sets, tuples, dataclasses, numeric edge cases (`int`/`float`/`NaN`/`Inf`), and volatile key exclusion so logically equivalent states always produce identical SHA-256 digests.
- **Prompt 1.2 (Pre-Hash Sanitization & Gate Hook):** Insert deterministic sanitization and schema/invariant checks before `before_state_hash` is computed.
- **Prompt 2.1 (Monotonic Chain & Crash-Recovery Hardening):** Audit `_find_latest_chain_tail`, `append`, and `verify_all` for out-of-order timestamps, partial mid-line writes, and corrupt-tail diagnostics.
- **Prompt 2.2 (Fast Indexed Lookups):** Add a secondary SQLite/sidecar index over `audit_YYYY_MM.jsonl` while keeping JSONL segments append-only and `verify_all()` authoritative.
- **Prompt 3.1 (State & Artifact Fixity in Checkpoints):** Bind `final_state_hash` and artifact fixity digest maps inside checkpoints *(base schema hooks implemented in `nexus_hash_audit_log.py`)*.
- **Prompt 3.2 (Asymmetric Signing & Out-of-Band Anchoring):** Compare HMAC-SHA256 vs. Ed25519 signatures and design off-host / T7 witness anchoring.
- **Prompt 4.1 (Complete `dry_run=True`):** *(Implemented in `nexus_pipeline_audit.py`.)*
- **Prompt 4.2 (Replay & Drift Diffing):** Diff two pipeline runs using `before_state_hash`, `after_state_hash`, and `state_changed` to pinpoint exact divergence steps.
- **Prompt 5.1 (Adversarial `unittest` Expansion):** Cover corrupted JSON, non-contiguous indices, cross-month breaks, stale checkpoints, missing key files, and non-mutating `--dry-run`.
- **Prompt 5.2 (Multi-Method Research Matrix):** Cross-check findings across Analytical, Empirical, Adversarial, and Systems lenses.

---

## 4. Four-Lens Cross-Angle Matrix

| Dimension | Analytical Lens | Empirical Lens | Adversarial Lens | Systems Lens |
| :--- | :--- | :--- | :--- | :--- |
| **Primary Artifact** | Chain & state invariants, hash equivalence | Timing, lock contention, log size & I/O cost | Tamper, gap, stale-head, truncation & rewrite cases | End-to-end pipeline, rotation, `--dry-run` & test flow |
| **Catches Best** | Logic/schema drift, broken `prev_hash` links | `fsync`/lock bottlenecks, `O(N)` scan cost | Post-hoc edits, deleted lines, forged checkpoints, truncations | Cross-step coupling, side effects, workflow friction |
| **Main Limitation** | Ignores runtime I/O & adversaries | Doesn't prove tamper resistance | Local host rewrite requires separate witness domain | Risks complexity without crisp boundaries |
| **Key Takeaway** | Canonicalize before hashing | Sync-per-append trades throughput for durability | Separate witness dir (e.g., T7) defeats local truncation | Keep log, transition wrapper, runner & tests modular |

---

## 5. Gaps Closed vs. Open for Future Evolution

- **Closed in this assimilation:**
  - Full `dry_run=True` / `--dry-run` execution path in `run_pipeline()` returning `steps` and `final_state_hash` with zero disk writes.
  - Optional `final_state_hash` and `artifact_fixity` fields in `export_checkpoint()` (covered by HMAC-SHA256 signature verification).
  - Full `unittest` suite including `FileWitnessAnchor` truncation and full-chain rewrite detection tests.
  - Atomic checkpoint replacement via `os.replace()`.
- **Open for next iterations:**
  - Asymmetric Ed25519 checkpoint signing for third-party verifiers.
  - Secondary SQLite lookup index alongside immutable `audit_YYYY_MM.jsonl` segments.
  - Cross-platform Windows locking fallback (`fcntl.flock` is POSIX-only).
  - Dedicated replay/drift diff CLI comparing two audited runs.
  - Mounting `FileWitnessAnchor` directly onto `/mnt/chromeos/removable/T7` during live checkpoints.
