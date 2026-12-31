#!/usr/bin/env python3
"""
QuantEvalLogger — 4-Bit vs FP16 & KV Cache Evaluation Harness (Pure Stdlib)
===========================================================================
Logs controlled quantization ablation runs with separate weight precision and
KV cache precision axes, TTFT, steady decode tok/s, peak memory, retries, and
pass-rate deltas into reproducible JSON and CSV reports.

Reference: 2026-12-30 discovery synthesis (Cobalt Notes quantization model).
Axiom: 1=1=1 (Human Intent == Digital Logic == Measured Execution)
"""

from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

# Approximate bytes per stored KV element (including typical block scales).
KV_BYTES_PER_VALUE: dict[str, float] = {
    "fp16": 2.0,
    "bf16": 2.0,
    "q8_0": 1.0625,
    "fp8": 1.0,
    "q4_0": 0.5625,
}


def estimate_kv_cache_gb(
    layers: int,
    kv_heads: int,
    head_dim: int,
    context_tokens: int,
    kv_precision: str = "fp16",
    batch: int = 1,
) -> float:
    """
    Estimates KV cache footprint in GiB:
      bytes = 2 * layers * kv_heads * head_dim * context_tokens * batch * bytes_per_value
    """
    key = kv_precision.lower()
    if key not in KV_BYTES_PER_VALUE:
        raise ValueError(
            f"Unsupported kv_precision '{kv_precision}'. Expected one of {sorted(KV_BYTES_PER_VALUE)}."
        )
    if min(layers, kv_heads, head_dim, context_tokens, batch) < 1:
        raise ValueError("Model geometry, context_tokens, and batch must be >= 1.")
    total_bytes = (
        2
        * layers
        * kv_heads
        * head_dim
        * context_tokens
        * batch
        * KV_BYTES_PER_VALUE[key]
    )
    return round(total_bytes / (1024 ** 3), 4)


@dataclass
class EvalRun:
    run_id: str
    model: str
    precision: str  # e.g., "fp16", "q4_k_m", "awq_4bit", "tq1_0"
    kv_precision: str  # e.g., "fp16", "q8_0", "fp8", "q4_0"
    context_tokens: int
    ttft_ms: float  # Time to First Token (ms)
    decode_tok_s: float  # Steady inter-token decode throughput
    peak_mem_gb: float  # Peak VRAM + RSS footprint (GB)
    passed: int
    total: int
    retries: int = 0
    flash_attention: bool = True
    notes: str = ""

    @property
    def pass_rate(self) -> float:
        return (self.passed / self.total) if self.total else 0.0


@dataclass
class EvalReport:
    baseline_run_id: str
    runs: list[EvalRun] = field(default_factory=list)

    def add_run(self, run: EvalRun) -> None:
        self.runs.append(run)

    def compute_rows(self) -> list[dict[str, Any]]:
        by_id = {r.run_id: r for r in self.runs}
        baseline = by_id.get(self.baseline_run_id)
        rows: list[dict[str, Any]] = []
        for r in self.runs:
            row: dict[str, Any] = asdict(r)
            row["pass_rate"] = round(r.pass_rate, 4)
            if baseline and r.run_id != baseline.run_id:
                row["pass_rate_delta"] = round(r.pass_rate - baseline.pass_rate, 4)
                row["ttft_delta_ms"] = round(r.ttft_ms - baseline.ttft_ms, 2)
                row["decode_speedup_x"] = (
                    round(r.decode_tok_s / baseline.decode_tok_s, 3)
                    if baseline.decode_tok_s
                    else None
                )
                row["peak_mem_delta_gb"] = round(r.peak_mem_gb - baseline.peak_mem_gb, 3)
            else:
                row["pass_rate_delta"] = 0.0
                row["ttft_delta_ms"] = 0.0
                row["decode_speedup_x"] = 1.0
                row["peak_mem_delta_gb"] = 0.0
            rows.append(row)
        return rows

    def write_reports(self, json_path: Path, csv_path: Path) -> list[dict[str, Any]]:
        rows = self.compute_rows()
        json_path.parent.mkdir(parents=True, exist_ok=True)
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "schema_version": "1.0.0",
            "baseline_run_id": self.baseline_run_id,
            "count": len(rows),
            "results": rows,
        }
        json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        if rows:
            fieldnames = list(rows[0].keys())
            with csv_path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(rows)
        return rows
