#!/usr/bin/env python3
"""Unified unittest suite for SovereignNexus research-hash assimilation."""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
import contextlib
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import hmac
import io
import json
import os
from pathlib import Path
import sys
import tempfile
from typing import Any
import unittest
from unittest import mock

WORKSPACE_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = WORKSPACE_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from nexus_hash_audit_log import (
    GENESIS_HASH,
    FileWitnessAnchor,
    RotatingHashAuditLog,
    canonical_json,
    compute_hmac_sha256,
    export_and_witness_checkpoint,
    verify_against_witness,
)
from nexus_pipeline_audit import (
    audited_transition,
    hash_state,
    main as pipeline_main,
    run_pipeline,
)


def _worker_append(log_dir_str: str, worker_id: int, count: int) -> None:
    """Top-level worker function required for ProcessPoolExecutor pickling."""
    log = RotatingHashAuditLog(log_dir_str)
    for seq in range(count):
        log.append(
            actor=f"worker-{worker_id}",
            event="BATCH_ITEM",
            details={"worker": worker_id, "seq": seq},
        )


@dataclass(frozen=True)
class _SampleState:
    label: str
    tags: set[str]


class TestRotatingHashAuditLog(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.base_path = Path(self.tmp_dir.name)
        self.log_dir = self.base_path / "audit_store"
        self.log = RotatingHashAuditLog(self.log_dir)

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def test_concurrent_appends_across_processes(self) -> None:
        workers = 4
        per_worker = 15
        expected_total = workers * per_worker

        with ProcessPoolExecutor(max_workers=workers) as pool:
            futures = [
                pool.submit(_worker_append, str(self.log_dir), w_id, per_worker)
                for w_id in range(workers)
            ]
            for fut in futures:
                fut.result()

        res = self.log.verify_all()
        self.assertTrue(res.ok, msg=res.reason)
        self.assertEqual(res.checked_entries, expected_total)

        all_records = []
        for seg in self.log.list_segments():
            all_records.extend(self.log._read_segment(seg))

        self.assertEqual([r["index"] for r in all_records], list(range(expected_total)))
        for i in range(1, len(all_records)):
            self.assertEqual(all_records[i]["prev_hash"], all_records[i - 1]["entry_hash"])

    def test_monthly_rotation_preserves_chain_continuity(self) -> None:
        r0 = self.log.append(
            actor="scheduler",
            event="MONTH_END_TICK",
            details={"phase": "nov-close"},
            timestamp_utc=datetime(2026, 11, 30, 23, 55, 0, tzinfo=timezone.utc),
        )
        r1 = self.log.append(
            actor="scheduler",
            event="MONTH_START_TICK",
            details={"phase": "dec-open"},
            timestamp_utc=datetime(2026, 12, 1, 0, 5, 0, tzinfo=timezone.utc),
        )
        r2 = self.log.append(
            actor="worker-a",
            event="PROCESS_RECORD",
            details={"item": 42},
            timestamp_utc=datetime(2026, 12, 17, 12, 0, 0, tzinfo=timezone.utc),
        )

        self.assertEqual(
            [p.name for p in self.log.list_segments()],
            ["audit_2026_11.jsonl", "audit_2026_12.jsonl"],
        )
        self.assertEqual(r0["prev_hash"], GENESIS_HASH)
        self.assertEqual(r1["prev_hash"], r0["entry_hash"])
        self.assertEqual(r2["prev_hash"], r1["entry_hash"])

        res = self.log.verify_all()
        self.assertTrue(res.ok, msg=res.reason)
        self.assertEqual(res.segments_checked, 2)
        self.assertEqual(res.checked_entries, 3)
        self.assertEqual(res.head_hash, r2["entry_hash"])

    def test_tamper_detection_payload_gap_and_malformed_json(self) -> None:
        self.log.append("system", "BOOT", {"version": "1.0"})
        self.log.append("system", "CONFIG_SET", {"retries": 3})
        self.log.append("system", "READY", {"status": "healthy"})

        seg_path = self.log.list_segments()[0]
        original_lines = seg_path.read_text(encoding="utf-8").splitlines()

        # Payload edit
        tampered = list(original_lines)
        obj1 = json.loads(tampered[1])
        obj1["details"]["retries"] = 999
        tampered[1] = canonical_json(obj1)
        seg_path.write_text("\n".join(tampered) + "\n", encoding="utf-8")
        res_edit = self.log.verify_all()
        self.assertFalse(res_edit.ok)
        self.assertEqual(res_edit.bad_index, 1)

        # Deleted middle entry
        seg_path.write_text(
            "\n".join([original_lines[0], original_lines[2]]) + "\n", encoding="utf-8"
        )
        res_gap = self.log.verify_all()
        self.assertFalse(res_gap.ok)
        self.assertEqual(res_gap.bad_index, 1)

        # Malformed JSON line
        seg_path.write_text("{not-json\n", encoding="utf-8")
        res_bad = self.log.verify_all()
        self.assertFalse(res_bad.ok)
        self.assertIn("Malformed JSON", res_bad.reason or "")

    def test_checkpoint_export_fixity_and_hmac_verification(self) -> None:
        key = b"super-secret-test-key-32-bytes!!"
        wrong_key = b"wrong-key-different-value-12345!"
        cp_path = self.base_path / "checkpoints" / "latest.json"

        self.log.append("runner", "STEP_1", {"ok": True})
        r_last = self.log.append("runner", "STEP_2", {"ok": True})

        cp = self.log.export_checkpoint(
            cp_path,
            hmac_key=key,
            final_state_hash=hash_state({"ok": True}),
            artifact_fixity={"b.txt": "bbb", "a.txt": "aaa"},
        )
        self.assertEqual(cp["head_hash"], r_last["entry_hash"])
        self.assertEqual(list(cp["artifact_fixity"].keys()), ["a.txt", "b.txt"])
        self.assertEqual(cp["signature"]["alg"], "HMAC-SHA256")

        v_ok = self.log.verify_checkpoint(cp_path, hmac_key=key)
        self.assertTrue(v_ok.ok, msg=v_ok.reason)
        self.assertTrue(v_ok.head_matches_log)
        self.assertTrue(v_ok.signature_ok)

        v_wrong = self.log.verify_checkpoint(cp_path, hmac_key=wrong_key)
        self.assertFalse(v_wrong.ok)
        self.assertFalse(v_wrong.signature_ok)

        # Tamper checkpoint head_hash
        cp_tampered = json.loads(cp_path.read_text(encoding="utf-8"))
        cp_tampered["head_hash"] = hashlib.sha256(b"forged").hexdigest()
        cp_path.write_text(json.dumps(cp_tampered, indent=2), encoding="utf-8")
        v_forged = self.log.verify_checkpoint(cp_path, hmac_key=key)
        self.assertFalse(v_forged.ok)
        self.assertFalse(v_forged.head_matches_log)
        self.assertFalse(v_forged.signature_ok)

        # Fresh signed checkpoint becomes stale once new entry is appended
        cp_fresh = self.log.export_checkpoint(cp_path, hmac_key=key)
        body_only = {k: v for k, v in cp_fresh.items() if k != "signature"}
        expected_sig = compute_hmac_sha256(key, canonical_json(body_only))
        self.assertTrue(hmac.compare_digest(expected_sig, cp_fresh["signature"]["value"]))

        self.log.append("runner", "STEP_3", {"ok": True})
        v_stale = self.log.verify_checkpoint(cp_path, hmac_key=key)
        self.assertFalse(v_stale.ok)
        self.assertFalse(v_stale.head_matches_log)
        self.assertTrue(v_stale.signature_ok)

    def test_unsigned_checkpoint_requires_allow_unsigned(self) -> None:
        cp_path = self.base_path / "checkpoints" / "unsigned.json"
        self.log.append("runner", "INIT", {})
        self.log.export_checkpoint(cp_path, hmac_key=None)

        self.assertFalse(self.log.verify_checkpoint(cp_path, allow_unsigned=False).ok)
        self.assertTrue(self.log.verify_checkpoint(cp_path, allow_unsigned=True).ok)


class TestFileWitnessAnchor(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.base_path = Path(self.tmp_dir.name)
        self.log = RotatingHashAuditLog(self.base_path / "audit_store")
        self.witness = FileWitnessAnchor(self.base_path / "external_witness")
        self.cp_path = self.base_path / "checkpoints" / "latest.json"
        self.key = b"witness-test-hmac-key-2026-solid"

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def test_witness_allows_forward_growth_and_catches_truncation_and_rewrite(self) -> None:
        self.log.append("sys", "E0", {"n": 0})
        self.log.append("sys", "E1", {"n": 1})
        _, receipt = export_and_witness_checkpoint(
            self.log, self.cp_path, self.witness, stream_id="core", hmac_key=self.key
        )
        self.assertEqual(receipt.checked_entries, 2)

        # Forward growth with refreshed checkpoint passes witness check
        self.log.append("sys", "E2", {"n": 2})
        self.log.export_checkpoint(self.cp_path, hmac_key=self.key)
        res_grow = verify_against_witness(
            self.log, self.cp_path, self.witness, stream_id="core", hmac_key=self.key
        )
        self.assertTrue(res_grow.ok, msg=res_grow.reason)

        # Missing stream receipt fails
        res_missing = verify_against_witness(
            self.log, self.cp_path, self.witness, stream_id="unknown", hmac_key=self.key
        )
        self.assertFalse(res_missing.ok)

        # Truncation: wipe log, re-append only 1 entry, forge matching checkpoint
        for seg in self.log.list_segments():
            seg.unlink()
        self.log.append("sys", "E0_NEW", {"n": 0})
        self.log.export_checkpoint(self.cp_path, hmac_key=self.key)
        res_trunc = verify_against_witness(
            self.log, self.cp_path, self.witness, stream_id="core", hmac_key=self.key
        )
        self.assertFalse(res_trunc.ok)
        self.assertIn("truncation", (res_trunc.reason or "").lower())

        # Witness refuses to anchor a smaller entry count
        cp_small = json.loads(self.cp_path.read_text(encoding="utf-8"))
        with self.assertRaises(ValueError):
            self.witness.record_checkpoint("core", cp_small)

        # Full-chain rewrite from GENESIS with same length (2 entries) is caught
        for seg in self.log.list_segments():
            seg.unlink()
        self.log.append("sys", "REWRITTEN_0", {"n": 99})
        self.log.append("sys", "REWRITTEN_1", {"n": 100})
        self.log.export_checkpoint(self.cp_path, hmac_key=self.key)
        res_rewrite = verify_against_witness(
            self.log, self.cp_path, self.witness, stream_id="core", hmac_key=self.key
        )
        self.assertFalse(res_rewrite.ok)
        self.assertIn("rewrite", (res_rewrite.reason or "").lower())


class TestAuditedTransitionAndPipeline(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.base_path = Path(self.tmp_dir.name)
        self.log_dir = self.base_path / "audit_log"
        self.log = RotatingHashAuditLog(self.log_dir)
        self.checkpoint_path = self.base_path / "checkpoints" / "run_latest.json"
        self.state_out_path = self.base_path / "state" / "final_state.json"
        self.hmac_key = b"pipeline-signing-key-2026-secret"

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def _read_all_records(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for seg in self.log.list_segments():
            out.extend(self.log._read_segment(seg))
        return out

    def test_hash_state_normalizes_dataclasses_and_sets(self) -> None:
        a = _SampleState(label="x", tags={"b", "a"})
        b = _SampleState(label="x", tags={"a", "b"})
        self.assertEqual(hash_state(a), hash_state(b))

    def test_mutation_noop_and_failed_transitions(self) -> None:
        @audited_transition(self.log, actor="pipe", event_name="STEP")
        def step_fn(state: dict[str, Any], mode: str) -> dict[str, Any]:
            if mode == "advance":
                return {**state, "step": state["step"] + 1}
            if mode == "noop":
                return dict(state)
            if mode == "boom":
                raise ValueError("Boom on step")
            raise AssertionError(mode)

        s0 = {"step": 0}
        s1 = step_fn(s0, "advance")
        s2 = step_fn(s1, "noop")
        with self.assertRaises(ValueError):
            step_fn(s2, "boom")
        s3 = step_fn(s2, "advance")
        self.assertEqual(s3["step"], 2)

        recs = self._read_all_records()
        self.assertEqual([r["event"] for r in recs], ["STEP", "STEP", "STEP_FAILED", "STEP"])
        self.assertTrue(recs[0]["details"]["state_changed"])
        self.assertFalse(recs[1]["details"]["state_changed"])
        self.assertIsNone(recs[2]["details"]["after_state_hash"])
        self.assertEqual(recs[2]["details"]["error_type"], "ValueError")
        self.assertTrue(recs[3]["details"]["state_changed"])
        self.assertTrue(self.log.verify_all().ok)

    def test_record_failures_false_propagates_without_logging(self) -> None:
        @audited_transition(
            self.log, actor="executor", event_name="COMMIT_BATCH", record_failures=False
        )
        def maybe_fail(state: dict[str, Any], should_fail: bool) -> dict[str, Any]:
            if should_fail:
                raise RuntimeError("Suppress failure log entry")
            return {**state, "committed": True}

        with self.assertRaises(RuntimeError):
            maybe_fail({"committed": False}, True)

        self.assertEqual(self._read_all_records(), [])
        self.assertEqual(self.log.list_segments(), [])

        nxt = maybe_fail({"committed": False}, False)
        self.assertTrue(nxt["committed"])
        self.assertEqual(len(self._read_all_records()), 1)
        self.assertTrue(self.log.verify_all().ok)

    def test_pipeline_progression_resume_cli_and_failure_exit(self) -> None:
        state_mid = self.base_path / "state" / "run1_state.json"
        s1 = run_pipeline(
            log_dir=self.log_dir,
            checkpoint_path=self.checkpoint_path,
            actor="test-runner",
            batches=[("batch-a", 10), ("batch-b", 25), ("batch-a", 5)],
            state_out=state_mid,
            hmac_key=self.hmac_key,
        )
        self.assertEqual(s1["final_state"]["batches"], ["batch-a", "batch-b"])
        self.assertEqual(s1["final_state"]["total_items"], 40)
        self.assertEqual(s1["checkpoint"]["checked_entries"], 5)
        self.assertEqual(s1["checkpoint"]["final_state_hash"], s1["final_state_hash"])
        self.assertTrue(s1["verification"]["ok"])

        s2 = run_pipeline(
            log_dir=self.log_dir,
            checkpoint_path=self.checkpoint_path,
            batches=[("batch-c", 15)],
            state_in=state_mid,
            hmac_key=self.hmac_key,
        )
        self.assertEqual(s2["final_state"]["total_items"], 55)
        self.assertEqual(s2["checkpoint"]["checked_entries"], 8)

        # CLI with env key
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.dict(os.environ, {"TEST_PIPELINE_KEY": "env-secret-key-value"}):
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = pipeline_main(
                    [
                        "--log-dir",
                        str(self.log_dir),
                        "--checkpoint",
                        str(self.checkpoint_path),
                        "--batch",
                        "cli-1:7",
                        "--batch",
                        "cli-2:3",
                        "--hmac-key-env",
                        "TEST_PIPELINE_KEY",
                    ]
                )
        self.assertEqual(code, 0, msg=err.getvalue())
        self.assertEqual(json.loads(out.getvalue())["final_state"]["total_items"], 10)

        # Forced post-run verification failure
        stderr_buf = io.StringIO()
        with mock.patch.object(
            RotatingHashAuditLog,
            "verify_checkpoint",
            return_value=mock.MagicMock(ok=False, reason="Simulated mismatch"),
        ):
            with self.assertRaises(RuntimeError):
                run_pipeline(
                    log_dir=self.log_dir,
                    checkpoint_path=self.checkpoint_path,
                    hmac_key=self.hmac_key,
                )
            with contextlib.redirect_stderr(stderr_buf):
                fail_code = pipeline_main(
                    ["--log-dir", str(self.log_dir), "--checkpoint", str(self.checkpoint_path)]
                )
        self.assertEqual(fail_code, 1)
        self.assertIn("Simulated mismatch", stderr_buf.getvalue())

    def test_dry_run_computes_hashes_without_writing_artifacts(self) -> None:
        summary = run_pipeline(
            log_dir=self.log_dir,
            checkpoint_path=self.checkpoint_path,
            actor="dry-run-runner",
            batches=[("dry-1", 12), ("dry-2", 18)],
            state_out=self.state_out_path,
            hmac_key=self.hmac_key,
            dry_run=True,
        )
        self.assertTrue(summary["dry_run"])
        self.assertEqual(summary["final_state"]["batches"], ["dry-1", "dry-2"])
        self.assertEqual(summary["final_state"]["total_items"], 30)
        self.assertEqual(summary["final_state_hash"], hash_state(summary["final_state"]))
        self.assertEqual(len(summary["steps"]), 4)
        for step in summary["steps"]:
            self.assertRegex(step["before_state_hash"], r"^[0-9a-f]{64}$")
            self.assertRegex(step["after_state_hash"], r"^[0-9a-f]{64}$")
        self.assertEqual(summary["steps"][-1]["after_state_hash"], summary["final_state_hash"])
        self.assertFalse(self.checkpoint_path.exists())
        self.assertFalse(self.state_out_path.exists())
        self.assertEqual(RotatingHashAuditLog(self.log_dir).list_segments(), [])

        # CLI --dry-run exits 0 with zero side effects
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = pipeline_main(
                [
                    "--log-dir",
                    str(self.log_dir),
                    "--checkpoint",
                    str(self.checkpoint_path),
                    "--state-out",
                    str(self.state_out_path),
                    "--batch",
                    "sim-1:9",
                    "--dry-run",
                ]
            )
        self.assertEqual(code, 0, msg=err.getvalue())
        payload = json.loads(out.getvalue())
        self.assertTrue(payload["dry_run"])
        self.assertEqual(payload["final_state"]["total_items"], 9)
        self.assertFalse(self.checkpoint_path.exists())
        self.assertFalse(self.state_out_path.exists())
        self.assertEqual(RotatingHashAuditLog(self.log_dir).list_segments(), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
