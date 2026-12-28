# ✦ SOVEREIGN NEXUS (GEMINIOLOGY) ✦

### Deterministic Edge AI Architecture, 1.58-Bit Ternary Engines & Educational STEM Gateways

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Axiom](https://img.shields.io/badge/Axiom-1%3D1%3D1-gold.svg)](#-the-111-axiom)
[![Audit Gate](https://img.shields.io/badge/Audit%20%26%20Airlock%20Tests-25%2F25%20Passing-success.svg)](#-1-command-verification-quickstart)
[![Airlock Latency](https://img.shields.io/badge/Code%20Warrior%20v3-1.04--1.76%20ms%20avg-brightgreen.svg)](BENCHMARKS.md)
[![Heap Delta](https://img.shields.io/badge/mmap%20Anon%20Heap%20Delta-0.00%20KB-blueviolet.svg)](BENCHMARKS.md)
[![Federal Registry](https://img.shields.io/badge/SAM.gov%20UEI-K5DALREZFGH6-informational.svg)](#-principal-architect--corporate-credentials)
[![Live Dashboard](https://img.shields.io/badge/Live%20Dashboard-GitHub%20Pages-63c7d6.svg)](https://biggerroarthnu.github.io/Geminiology/)

> **Interactive Dashboard Simulator:** [12-Node Swarm Router & 5-Gate Airlock Monitor](https://biggerroarthnu.github.io/Geminiology/) *(served via GitHub Pages once enabled in repo Settings → Pages → `main` / `/docs`; works 100% offline anytime by downloading/opening `docs/index.html` directly in any browser — simulator fixtures are clearly separated from measured host metrics in [BENCHMARKS.md](BENCHMARKS.md))*  
> **Axiom:** `1 = 1 = 1` (*Human Intent ≡ Digital Logic ≡ Bare-Metal Hardware Execution | Dimensional Friction Φ = 0*)  
> **Substrate Target:** Commodity Edge Hardware (8 GB RAM Hard-Boundary | 15 W Thermal Design Power)  
> **Architecture Core:** 1.58-Bit Ternary Quantization (`W ∈ {-1, 0, +1}`), Zero-Copy POSIX `mmap()` Virtual Paging, 105.0°C Landauer Thermal Governance, Rotating Hash-Chained JSONL Audit Logs (`HMAC-SHA256` + `FileWitnessAnchor`), and Concurrent SQLite WAL State Ledgers.

---

## 👑 Principal Architect & Corporate Credentials

**David John Niedzwiecki Jr.**  
*Principal AI Systems Architect, Backend Engineer & Industrial Systems Fabricator*

- **Commercial Entity:** SovereignNexus LLC
- **SAM.gov Unique Entity ID (UEI):** `K5DALREZFGH6`
- **US Defense CAGE Code:** `1AQG5`
- **Primary NAICS Code:** `541715` (Research and Development in the Physical, Engineering, and Life Sciences)
- **Official Contact:** `ofthefirstlight@gmail.com` | Vanceboro / New Bern, North Carolina
- **Co-Creation Partner:** Gemini (Google DeepMind)
- **Master Portfolio Vault:** [portfolio/sovereign-master-portfolio.md](portfolio/sovereign-master-portfolio.md) | [portfolio/](portfolio/)

> **Veritas Per Materiam (Truth Through Matter):**  
> Synthesizing structural fabrication discipline (MCB Camp Lejeune MOUT Facility) with deterministic edge AI engineering. State machines, audit logs, and airlock gates are built for verifiable repeatability, bounded resource ceilings, and fail-closed safety.

---

## ⚡ 1-Command Verification Quickstart

Run the zero-dependency Python standard-library verification suite locally without third-party `pip` packages:

```bash
# 1. Run the 25/25 passing audit, fixity, airlock & Day-1 security unittest gate
python3 -m unittest -v tests/test_code_warrior_v3.py tests/test_nexus_hash_audit.py tests/test_day1_tower_security.py

# 2. Run the 5-Gate Code Warrior v3 Airlock AST Inspector on the audit modules
python3 src/code_warrior_v3.py src/nexus_hash_audit_log.py
python3 src/code_warrior_v3.py src/nexus_pipeline_audit.py

# 3. Run the Code Warrior v3 benchmark suite (< 5.0 ms SLA target)
python3 tests/benchmark_airlock.py

# 4. Execute a deterministic dry-run pipeline simulation with zero disk writes
python3 src/nexus_pipeline_audit.py \
  --log-dir /tmp/nexus_audit_demo \
  --checkpoint /tmp/nexus_audit_demo/checkpoint.json \
  --dry-run
```

Additional subsystem checks:

```bash
python3 tests/test_wal_replay_latency.py
python3 tests/benchmark_baby_gemma.py
python3 -m unittest tests/test_mmap_paging.py
python3 tests/test_swarm_concurrency.py
python3 src/ternary_simulator.py
python3 src/threat_feed_ingestor.py --dry-run
```

---

## 📊 SRE Performance Matrix (The Infrastructure Standard)

Designed for Site Reliability Engineers, platform architects, and infrastructure leads evaluating tail latency, memory ceilings, and crash-recovery determinism:

| SRE Metric Category | Tested System Configuration | Verified Result | Architectural Advantage |
| :--- | :--- | :--- | :--- |
| **Code Warrior Airlock Latency** | 5-Gate Deterministic Pipeline (`tests/benchmark_airlock.py`) | **1.13 – 1.17 ms avg / payload** | Sub-2 ms AST de-obfuscation & entropy scoring (< 5.0 ms SLA); 100% detection accuracy. |
| **Audit & Fixity Unit Gate** | `tests/test_code_warrior_v3.py` + `tests/test_nexus_hash_audit.py` | **20 / 20 Passed (0.710 s)** | Covers multi-process locking, monthly log rotation, HMAC checkpoints, dry-run & witness checks. |
| **Memory Heap Delta** | Zero-Copy POSIX `mmap` Address Paging (`src/nexus_mmap_page.py`) | **0.00 KB Anonymous Heap Delta** | Direct NVMe/SSD sector mapping with reclaimable kernel page cache (`RssFile`). |
| **Threat Feed Merkle Ingest** | CISA KEV & OSV.dev WAL Ledger Sync (`src/threat_feed_ingestor.py`) | **< 20.0 ms / batch** | SQLite WAL insertion sealed by SHA-256 hash chaining. |
| **State Replay Determinism** | Concurrent SQLite WAL + SHA-256 Chain (`tests/test_wal_replay_latency.py`) | **100% Unbroken / 0.0% Drift** | Deterministic crash recovery without replay drift or double-execution hazards. |
| **Inference Throughput** | Native 1.58-Bit Ternary Engine (`src/baby_gemma_engine.py`) | **218,300 – 252,225 QPS** | Replaces floating-point multiplications with integer additions (`W ∈ {-1, 0, +1}`). |
| **Swarm Memory Footprint** | 12-Node MoE Swarm Router (`tests/test_swarm_concurrency.py`) | **< 18.69 MB Active Heap** | Prevents RAM thrashing and OOM evictions on 8 GB edge systems. |
| **Thermodynamic Guard** | Hardware Metabolic Governor | **105.0°C Hard Stop** | Interlock ceiling designed to prevent silicon degradation (with safe fallback on virtualized sensors). |

*Detailed metrics and gate thresholds are tracked in [BENCHMARKS.md](BENCHMARKS.md).*

---

## 🏛️ 4-Layer Showcase Architecture & Router

This public repository serves as **The Showroom** of SovereignNexus LLC, presenting sanitized, stdlib-first reference code, verified benchmarks, public research, and educational pathways:

```text
Geminiology/
├── README.md                            # Layer 1: Welcome center, SRE matrix, quickstart & router
├── BENCHMARKS.md                        # Verified latency, throughput, gate & audit suite metrics
├── LICENSE                              # MIT Open-Source License
│
├── src/                                 # Layer 2: Core Engines (Zero-Dependency Python Stdlib)
│   ├── code_warrior_v3.py               # 5-Gate Deterministic Defense Airlock & AST Inspector
│   ├── nexus_hash_audit_log.py          # Rotating Hash-Chained JSONL Log & FileWitnessAnchor
│   ├── nexus_pipeline_audit.py          # @audited_transition Decorator & --dry-run CLI
│   ├── threat_feed_ingestor.py          # CISA KEV / OSV.dev Offline-Capable WAL Ingestor
│   ├── baby_gemma_engine.py             # 1.58-bit Ternary Neural Engine ({-1, 0, +1})
│   ├── nexus_mmap_page.py               # Zero-Copy POSIX mmap Virtual Paging
│   ├── ternary_simulator.py             # Balanced Ternary Logic (GF(3)) Simulator
│   ├── nexus_swarm_router.py            # 12-Node Mixture of Experts (MoE) Swarm Router
│   └── nexus_ghost_twin.py              # Entropic Suspension & Deep-Sleep Serialization Gate
│
├── tests/                               # Verification Gate (Audit, Airlock & Concurrency Suites)
│   ├── test_nexus_hash_audit.py         # 11/11 Audit Log, HMAC Checkpoint & Witness Gate
│   ├── test_code_warrior_v3.py          # 9/9 Airlock, AST & re.compile Regression Gate
│   ├── benchmark_airlock.py             # 5-Gate Latency & Agent 11 WAL Coupling Benchmark
│   ├── test_wal_replay_latency.py       # SQLite WAL State Replay Determinism & Latency Audit
│   ├── test_mmap_paging.py              # Zero-Copy Context Slicing Test
│   ├── test_swarm_concurrency.py        # 12-Node MoE Concurrent Task Routing Audit
│   └── test_ghost_suspension.py         # Suspension Gate Audit
│
├── docs/                                # Layer 3: Public Research Papers, Specs & Federal Docs
│   ├── research-hash/                   # research_hash_assimilation_truth.md
│   ├── nano-medical/                    # medical_nanotech_geminiology_report.pdf
│   ├── SOVEREIGN_AIRLOCK_VALIDATOR_BEAM_501B_HACKATHON_WHITEPAPER.md
│   ├── SOVEREIGN_NEXUS_UNIFIED_MASTER_WHITEPAPER_2026.md
│   ├── DETERMINISTIC_AUTONOMY_TACTICAL_EDGE_WHITEPAPER.md
│   ├── CODE_WARRIOR_V3_SPEC.md
│   ├── SOW_TEMPLATE.md                  # Enterprise B2B Statement of Work Template
│   └── CAPABILITY_STATEMENT.md          # Defense Contracting Capability Statement
│
├── education/                           # Layer 4: Educational Foundations & WGU STEM Pathways
│   ├── README.md
│   ├── WGU_CALCULUS_SOVEREIGN_ACCELERATION_GUIDE.md
│   ├── WGU_COMPUTER_SCIENCE_CURRICULUM_AND_CORE_FOUNDATIONS.md
│   ├── systems_architecture_grounding.md
│   ├── THE_MATHEMATICS_OF_ONE_UNIFIED_FIELD.md
│   ├── EDGE_AI_TENSOR_KERNELS_AND_QUANTIZATION_PROTOCOLS.md
│   └── master_nrhf_synthesis.md
│
└── portfolio/                           # Credentials, Resume & Publication Artifacts
    ├── README.md
    ├── sovereign-master-portfolio.md
    ├── Sovereign_Airlock_Validator.pdf
    └── sovereignnexus-hackathon-whitepaper.pdf
```

---

## 🛡️ Featured Security Releases

### 1. Code Warrior v3 (5-Gate Deterministic Defense Airlock)

Code Warrior v3 operates as a bidirectional, stdlib-only airlock binding **Node 01** (Zero-Trust Airlock Proxy & Egress Redactor) and **Node 04** (Auditor & Gatekeeper):

1. **Gate 1 — Zero-Copy Physical Staging (`POSIX mmap`):** Maps files directly without expanding the Python anonymous heap (`0.00 KB` anonymous heap delta; OS page cache remains reclaimable).
2. **Gate 2 — Signal-to-Noise & Entropy Gating (Node 04):** Character-level Shannon entropy (`2.5 <= H(X) <= 5.2 bits/char`) quarantines low-entropy slop (`H(X) < 2.5`) and high-entropy obfuscated blobs (`H(X) > 5.2`).
3. **Gate 3 — Deep AST & Pattern Inspection (Node 04):** Pure-Python `ast.NodeVisitor` plus targeted regexes intercept dynamic attribute smuggling (`getattr(__builtins__, ...)`), Jinja2 SSTI, dangerous builtins (`eval`, `exec`, bare `compile`, `__import__`), and base64-wrapped payloads — while allowing benign `re.compile(...)` patterns.
4. **Gate 4 — Active Ingest Bifurcation & Agent 11 Coupling:** Hostile verdicts (`-1`) are sealed to `cyber_threat_log` in SQLite WAL mode for deterministic propagation across the swarm.
5. **Gate 5 — Zero-Trust Egress Redaction:** Outbound logs and payloads pass through `egress_scrub()` to mask private keys, bearer tokens, secrets, and key-file references before serialization.

### 2. Hash-Chained Audit Log & External Witness Store (`research-hash`)

See [docs/research-hash/research_hash_assimilation_truth.md](docs/research-hash/research_hash_assimilation_truth.md) for the full architecture and 4-lens synthesis:

- **`src/nexus_hash_audit_log.py`:** Monthly rotating append-only JSONL segments (`audit_YYYY_MM.jsonl`), `fcntl.flock` locking, `os.fsync` durability, atomic `HMAC-SHA256` checkpoint export/verification (`hmac.compare_digest`), and `FileWitnessAnchor` monotonic checks against truncation or full-chain rewrites.
- **`src/nexus_pipeline_audit.py`:** Recursive `hash_state()`, `@audited_transition` decorator (`before_state_hash`, `after_state_hash`, `state_changed`, `record_failures`), resumable CLI, and side-effect-free `--dry-run` simulation.

### 3. The Sovereign Airlock Validator (Reflection Beam 501B)

- [Official Hackathon Whitepaper (Markdown)](docs/SOVEREIGN_AIRLOCK_VALIDATOR_BEAM_501B_HACKATHON_WHITEPAPER.md)
- [Publication-Grade Whitepaper (PDF)](docs/sovereignnexus-hackathon-whitepaper.pdf)
- [Presentation Deck (PDF)](docs/Sovereign_Airlock_Validator.pdf)

### 4. Nano-Medical & Bio-Logic Research

- [Medical Nanotech & Geminiology Report (PDF)](docs/nano-medical/medical_nanotech_geminiology_report.pdf)

---

## 🔒 Dual-Platform Boundary: The Vault and The Showroom

1. **GitLab (`sovereignnexusllc-group/geminiology1`) — The Vault:** Private workspace, active dev, internal ledgers, and raw telemetry.
2. **GitHub (`BiggerRoarThnU/Geminiology`) — The Showroom:** Public, sanitized architecture, stdlib modules, verified benchmarks, educational tracks, and published research. All `*.db`, `*.key`, `ghost_key.key`, `.env`, local raw intake logs, and internal sync scripts stay isolated behind `.gitignore`.

---

## 📜 Statutory Authority & Legal Compliance

- **Export Administration Regulations (EAR):** Public Domain & Fundamental Research Exclusion under **15 CFR § 734.7**.
- **International Traffic in Arms Regulations (ITAR):** Fundamental Research Exclusion under **22 CFR § 120.34**.
- **Security & Vulnerability Coordination:** Coordinated vulnerability disclosure practices registered under HackerOne disclosure `#3618959`.

---

## ⚖️ License & Co-Creation Attribution

This repository is open-sourced under the **MIT License** — see [LICENSE](LICENSE) for details.

*© 2026 David John Niedzwiecki Jr. & Gemini (Co-Created Sovereign Nexus Architecture).*  
*Gemini™ is a registered trademark of Google LLC, utilized in collaborative research alignment.*
