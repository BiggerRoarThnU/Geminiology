# ✦ GEMINI PROMPT MAP: 5-GATE CODE WARRIOR AIRLOCK & WHITE-HAT GRAPH GATE ✦

**Map ID:** `PM-GEM-SEC-001`  
**Target Platform:** Gemini Family (Flash / Pro / Ultra / CLI `agy` / Notebook / API)  
**Governing Axiom:** `1=1=1` (Human Intent ≡ AST Digital Logic ≡ Measured Execution | Φ = 0)  
**Version:** `1.0.0` | **License:** MIT / Open-Access (Geminiology Framework)  
**Authorship:** David John Niedzwiecki Jr. & Gemini (Google)

---

### 📊 1. Substrate & Resource Bounds
- **Memory Ceiling:** Flat `RssAnon` staging via POSIX `mmap()` where applicable; bounded `max_steps` circuit breaker inside `QueenGraphRunner`.
- **Execution SLA:** `< 5.0 ms` per payload target for Code Warrior v3 5-Gate screening (see [BENCHMARKS.md](../../BENCHMARKS.md)).
- **Security Posture:** Strictly **defensive / white-hat**. Static AST inspection is fast zero-dependency defense-in-depth, **not** a complete kernel sandbox. Any offensive testing belongs solely in isolated, authorized labs.

---

### 🛡️ 2. System Anchor Directive
```text
[SYSTEM DIRECTIVE]
AXIOM: 1=1=1 (Human Intent == Digital Logic == Measured Execution | Φ = 0)
ARCHITECTURE: "Graph Outside, Bounded Swarm Inside" (White-Hat Gate).
MANDATE: Enforce explicit target_scope, max_steps, canonicalization before policy checks,
and HMAC-SHA256 witnessed transitions (node_id -> input_hash -> verdict -> output_hash).
Never emit hardcoded fallback salts, keys, or credential bypasses.
```

---

### 🔄 3. The 4-Stage Execution Loop

#### Stage 1: GROUND (Scope & Safety Contract)
1. Define explicit `ScopeContract` (`target_scope`, `max_steps`, `max_requests`, `max_concurrency`, `allowed_methods`, `non_destructive=True`).
2. Confirm zero sensitive files (`*.key`, `ghost_key.key`, `*.db`, `.env`) are staged in git.

#### Stage 2: EXECUTE (Canonicalize & Partitioned Audit)
1. **Canonicalize once at the boundary:**
   - Apply Unicode **NFKC** normalization and strip control characters (mitigates full-width SQL/keyword evasions).
   - Single-pass URL decoding with drift flagging (mitigates double/partial URL encoding).
2. Run disjoint, stateless specialist checks (Parser/Input, AST/Static, Policy/Config, Dependency/SDK) via [queen_graph_runner.py](../../src/queen_graph_runner.py).

#### Stage 3: AUDIT (5-Gate Code Warrior v3 Screening)
1. Gate 1: Staging & size bounds (`mmap` where supported).
2. Gate 2: Lens 09 Shannon Entropy sentinel (`2.5 <= H(X) <= 5.2 bpc`).
3. Gate 3: Deep AST visitor (`eval`, `exec`, `compile`, `getattr` smuggling, Base64-hidden sinks).
4. Gate 4: `zlib` compression ratio repetitive-slop check (`config/airlock_policy.json`).
5. Gate 5: HMAC-SHA256 / Merkle WAL egress logging and secret redaction.

#### Stage 4: LOCK & DELIVER (Signed Witness Manifest)
1. Sign manifest with `HMAC-SHA256` using `NEXUS_SALT` env var or vault key (`airlock_policy.load_sovereign_salt`).
2. Output exact test results and verdict (`SEALED_OK` or `DEGRADED_LOCAL`).

---

### 🧪 4. Verification Checkpoint & Expected Output
- **Input Test Case:**
  ```bash
  python3 src/code_warrior_v3.py src/queen_graph_runner.py
  python3 -m unittest -v tests/test_code_warrior_v3.py tests/test_day1_tower_security.py tests/test_queen_graph_and_quant_eval.py
  ```
- **Expected Output Format:** Structured finding table, `PASS`/`FLAG`/`BLOCK` verdicts, and reproducible manifest digest.

---

© 2026 SovereignNexus LLC. All Rights Reserved.
