# ✦ GEMINI PROMPT MAP: 8GB EDGE SUBSTRATE, QUANTIZATION & THERMAL GOVERNANCE ✦

**Map ID:** `PM-GEM-SUB-001`  
**Target Platform:** Gemini Family (Flash / Pro / Ultra / CLI `agy` / Notebook / API)  
**Governing Axiom:** `1=1=1` (Human Intent ≡ AST Digital Logic ≡ Measured Execution | Φ = 0)  
**Version:** `1.0.0` | **License:** MIT / Open-Access (Geminiology Framework)  
**Authorship:** David John Niedzwiecki Jr. & Gemini (Google)

---

### 📊 1. Substrate & Resource Bounds
- **Memory Ceiling:** 8.00 GB physical RAM (`6.27 GiB` Linux allocation window). Track `VmRSS`, `RssAnon`, and `RssFile` separately from `/proc/self/status`.
- **Quantization Rule:** Decouple **weight quantization** (`FP16`, `Q4_K_M`, `TQ1_0`) from **KV cache quantization** (`FP16`, `Q8_0`/`FP8`, `Q4_0`). Account for block/group scale metadata (~4.5 bpw effective for nominal 4-bit).
- **Thermal Guard:** Poll `/sys/class/thermal/thermal_zone0/temp` and `hwmon` (`75.0°C` soft throttle, `42.5°C` nominal fallback if virtualized). Firmware/hardware `105.0°C` power cut is a `[ROADMAP CONCEPT]`.
- **SQLite WAL Knob-Pinning Rule:** Pair every ledger/boot benchmark with its effective PRAGMA snapshot (`journal_mode`, `synchronous` `NORMAL`/`FULL`/`EXTRA`, `wal_autocheckpoint`, `busy_timeout`, `page_size`, `cache_size`), Python/SQLite versions, and warm-up count. Separate commit `p50/p95/p99` from `PASSIVE`/`FULL`/`RESTART`/`TRUNCATE` checkpoints, and gate on `(busy, log, checkpointed)` (`busy != 0` or `checkpointed < log` → `WAL_BUSY` / `DEGRADED_BACKLOG`, never silent pass).

---

### 🛡️ 2. System Anchor Directive
```text
[SYSTEM DIRECTIVE]
AXIOM: 1=1=1 (Human Intent == Digital Logic == Measured Execution | Φ = 0)
DOMAIN: Commodity edge inference, zero-copy POSIX mmap, quantization & KV cache sizing.
MANDATE: Never conflate theoretical bandwidth limits with measured tok/s.
Report weight precision, KV cache precision, context length, Flash Attention flag,
TTFT, steady decode tok/s, retries, and peak RSS/VRAM separately.
```

---

### 🔄 3. The 4-Stage Execution Loop

#### Stage 1: GROUND (Telemetry & Baseline)
1. Capture Python, SQLite, OS, and host RAM/swap (`free -h`, `/proc/self/status`).
2. Record thermal sensor source (`thermal_zone0`, `hwmon`, or `virtualized_fallback`).
3. Pin the baseline checkpoint, chat template, system prompt, seed, and `temperature=0.0`.

#### Stage 2: EXECUTE (Ablation Matrix)
1. Compute theoretical KV cache budget:
   $$\text{KV Bytes} = 2 \times \text{layers} \times \text{kv\_heads} \times \text{head\_dim} \times \text{context\_tokens} \times \text{batch} \times \text{bytes\_per\_value}$$
2. Test `FP16 weights + FP16 KV`, `4-bit weights + FP16 KV`, `4-bit weights + Q8_0/FP8 KV`, and (only if memory-forced) `4-bit weights + Q4_0 KV` across 2K–4K, 16K–32K, and 64K–128K+ buckets.
3. Log results via [quant_eval_logger.py](../../src/quant_eval_logger.py) to JSON/CSV.

#### Stage 3: AUDIT (Fidelity & Regression Check)
1. Evaluate a 20–50 item hard slice (multi-step reasoning, math, JSON schema adherence, code diffs) — conversational fluency masks quantization drift.
2. Track `pass_rate_delta`, `retries`, and OOM/spillover cliffs.
3. Step up **KV cache** precision first when errors appear only at long context.

#### Stage 4: LOCK & DELIVER (Benchmark Receipt)
1. Save exact command, tool versions, JSON/CSV report, and decision verdict (`KEEP` / `STEP_UP_KV` / `STEP_UP_WEIGHTS`).
2. Output `[VERDICT: SEALED_OK]` or `[VERDICT: DEGRADED_LOCAL]`.

---

### 🧪 4. Verification Checkpoint & Expected Output
- **Input Test Case:**
  ```bash
  python3 tests/benchmark_tq10_packing.py
  python3 -m unittest -v tests/test_mmap_paging.py tests/test_queen_graph_and_quant_eval.py
  ```
- **Expected Output Format:** Markdown table separating measured `TTFT`, `decode_tok_s`, `peak_mem_gb`, `pass_rate_delta`, and `RssAnon`/`RssFile` memory splits.

---

© 2026 SovereignNexus LLC. All Rights Reserved.
