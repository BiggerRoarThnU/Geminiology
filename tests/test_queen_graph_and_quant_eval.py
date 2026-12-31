#!/usr/bin/env python3
"""Unit tests for QueenGraphRunner and QuantEvalLogger."""

from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path

from src.quant_eval_logger import EvalReport, EvalRun, estimate_kv_cache_gb
from src.queen_graph_runner import (
    QueenGraphRunner,
    ScopeContract,
    canonicalize_node,
    normalize_input,
)


class TestQueenGraphRunner(unittest.TestCase):
    def setUp(self) -> None:
        self.key = b"unit-test-ephemeral-hmac-key-2026"
        self.scope = ScopeContract(target_scope="local-unit-test", max_steps=4)

    def test_clean_input_passes(self) -> None:
        res = normalize_input("created_at")
        self.assertEqual(res["normalized"], "created_at")
        self.assertFalse(res["flagged"])

    def test_full_width_unicode_flags_drift(self) -> None:
        # Full-width "SELECT" mimics SQL sort filter evasion (#2 theme)
        token = "\uff33\uff25\uff2c\uff25\uff23\uff34"
        res = canonicalize_node({"input": token, "strict_ascii": False})
        self.assertEqual(res["normalized"], "SELECT")
        self.assertTrue(res["unicode_drift_detected"])
        self.assertEqual(res["verdict"], "FLAG")

        strict = canonicalize_node({"input": token, "strict_ascii": True})
        self.assertEqual(strict["verdict"], "BLOCK")

    def test_double_url_encoding_blocked(self) -> None:
        # %252f decodes once to %2f, still encoded -> BLOCK
        res = canonicalize_node({"input": "%252fetc%252fpasswd"})
        self.assertTrue(res["double_encoding_detected"])
        self.assertEqual(res["verdict"], "BLOCK")

    def test_manifest_chain_and_hmac_verification(self) -> None:
        runner = QueenGraphRunner(scope=self.scope, secret_key=self.key)
        runner.run_node("canon_1", {"input": "safe_token"}, canonicalize_node)
        runner.run_node("canon_2", {"input": "\uff33elect"}, canonicalize_node)
        bundle = runner.export_signed_bundle()
        self.assertEqual(bundle["record_count"], 2)
        self.assertTrue(QueenGraphRunner.verify_bundle(bundle, self.key))

        # Wrong key fails verification
        self.assertFalse(QueenGraphRunner.verify_bundle(bundle, b"wrong-key"))

        # Tampering with a record breaks verification
        tampered = json.loads(json.dumps(bundle))
        tampered["manifest"][0]["verdict"] = "BLOCK"
        self.assertFalse(QueenGraphRunner.verify_bundle(tampered, self.key))

    def test_circuit_breaker_max_steps(self) -> None:
        runner = QueenGraphRunner(
            scope=ScopeContract(target_scope="local-unit-test", max_steps=2),
            secret_key=self.key,
        )
        runner.run_node("s1", {"input": "a"}, canonicalize_node)
        runner.run_node("s2", {"input": "b"}, canonicalize_node)
        with self.assertRaises(RuntimeError):
            runner.run_node("s3", {"input": "c"}, canonicalize_node)

    def test_circuit_breaker_max_blocked(self) -> None:
        runner = QueenGraphRunner(
            scope=ScopeContract(target_scope="local-unit-test", max_steps=10),
            secret_key=self.key,
            max_blocked=2,
        )
        runner.run_node("b1", {"input": "%252f"}, canonicalize_node)
        runner.run_node("b2", {"input": "%252e"}, canonicalize_node)
        with self.assertRaises(RuntimeError):
            runner.run_node("b3", {"input": "safe"}, canonicalize_node)


class TestQuantEvalLogger(unittest.TestCase):
    def test_kv_cache_estimator_precision_ordering(self) -> None:
        fp16 = estimate_kv_cache_gb(
            layers=80, kv_heads=8, head_dim=128, context_tokens=32768, kv_precision="fp16"
        )
        q8 = estimate_kv_cache_gb(
            layers=80, kv_heads=8, head_dim=128, context_tokens=32768, kv_precision="q8_0"
        )
        q4 = estimate_kv_cache_gb(
            layers=80, kv_heads=8, head_dim=128, context_tokens=32768, kv_precision="q4_0"
        )
        self.assertGreater(fp16, q8)
        self.assertGreater(q8, q4)
        self.assertAlmostEqual(fp16, 10.0, places=3)

    def test_report_deltas_and_export(self) -> None:
        report = EvalReport(baseline_run_id="base_fp16")
        report.add_run(
            EvalRun(
                run_id="base_fp16",
                model="Model-70B",
                precision="fp16",
                kv_precision="fp16",
                context_tokens=32768,
                ttft_ms=640.0,
                decode_tok_s=14.2,
                peak_mem_gb=152.0,
                passed=46,
                total=50,
            )
        )
        report.add_run(
            EvalRun(
                run_id="cand_q4_kv_q8",
                model="Model-70B",
                precision="q4_k_m",
                kv_precision="q8_0",
                context_tokens=32768,
                ttft_ms=590.0,
                decode_tok_s=28.4,
                peak_mem_gb=49.5,
                passed=45,
                total=50,
                retries=2,
            )
        )

        with tempfile.TemporaryDirectory() as tmp:
            jpath = Path(tmp) / "eval_report.json"
            cpath = Path(tmp) / "eval_report.csv"
            rows = report.write_reports(jpath, cpath)

            self.assertEqual(len(rows), 2)
            cand = rows[1]
            self.assertAlmostEqual(cand["pass_rate_delta"], -0.02, places=4)
            self.assertAlmostEqual(cand["ttft_delta_ms"], -50.0, places=2)
            self.assertAlmostEqual(cand["decode_speedup_x"], 2.0, places=3)
            self.assertAlmostEqual(cand["peak_mem_delta_gb"], -102.5, places=3)

            loaded = json.loads(jpath.read_text(encoding="utf-8"))
            self.assertEqual(loaded["count"], 2)
            with cpath.open("r", encoding="utf-8") as handle:
                csv_rows = list(csv.DictReader(handle))
            self.assertEqual(len(csv_rows), 2)


if __name__ == "__main__":
    unittest.main()
