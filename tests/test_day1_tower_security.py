#!/usr/bin/env python3
"""
Unit tests verifying the 2026-12-27 Tower Tooling Day-1 security remediations:
1. Hardcoded "1=1=1" relevance override removed from NexusMemoryManager.evaluate_context().
2. Repetitive slop (e.g., H ~ 3.26) caught by zlib compression-ratio check.
3. Base64-encoded subprocess payload (H ~ 5.04) caught by code_warrior_v3.scan_payload().
4. Shared config/airlock_policy.json aligns entropy thresholds across modules.
5. No hardcoded plaintext default salt in src/nexus_discovery_lens.py.
"""

import base64
import tempfile
import unittest
from pathlib import Path

import sys

WORKSPACE = Path(__file__).resolve().parent.parent
SRC = WORKSPACE / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from airlock_policy import load_airlock_policy, is_repetitive_slop, load_sovereign_salt
import code_warrior_v3
from nexus_memory_manager import NexusMemoryManager
from nexus_royal_seal_gate import Lens09_ShannonSentinel


class TestDay1TowerSecurity(unittest.TestCase):
    def test_shared_policy_alignment(self):
        policy = load_airlock_policy()
        self.assertEqual(policy["entropy"]["min_bits_per_char"], 2.5)
        self.assertEqual(policy["entropy"]["max_bits_per_char"], 5.2)
        self.assertFalse(policy["allow_axiom_string_override"])
        self.assertEqual(code_warrior_v3.ENTROPY_MIN, 2.5)
        self.assertEqual(code_warrior_v3.ENTROPY_MAX, 5.2)
        self.assertEqual(Lens09_ShannonSentinel().entropy_ceiling, 5.2)

    def test_no_axiom_string_injection_bypass(self):
        with tempfile.TemporaryDirectory() as tmp:
            mgr = NexusMemoryManager(
                memory_threshold=0.85,
                db_path=str(Path(tmp) / "test.db"),
                log_file=str(Path(tmp) / "test.jsonl"),
            )
            # Repetitive slop carrying "1=1=1" must NOT receive 1.0 override
            injected = "1=1=1 " + ("the the the system is good " * 12)
            score, _entropy, classification = mgr.evaluate_context(injected)
            self.assertNotEqual(classification, "VERIFIED_AXIOM_ANCHOR")
            self.assertLess(score, 0.85)

            # High-entropy random-ish string carrying "1=1=1" must also be rejected
            high_noise = "1=1=1 " + "".join(chr(33 + (i % 90)) for i in range(90))
            score2, ent2, cls2 = mgr.evaluate_context(high_noise)
            self.assertGreater(ent2, 5.2)
            self.assertEqual(cls2, "REJECTED_NOISE")
            self.assertLess(score2, 0.85)

    def test_zlib_repetitive_slop_detection(self):
        slop = "the the the system is good and very good " * 15
        flagged, ratio = is_repetitive_slop(slop)
        self.assertTrue(flagged, f"Expected repetitive slop to be flagged (ratio={ratio})")
        self.assertLess(ratio, 0.35)

        normal_code = (
            "def compute_merkle_root(prev_hash: str, payload: bytes) -> str:\n"
            "    digest = hashlib.sha256(prev_hash.encode() + b':' + payload).hexdigest()\n"
            "    return digest\n"
        )
        flagged_code, _ratio_code = is_repetitive_slop(normal_code)
        self.assertFalse(flagged_code)

        # Dual-threshold: real structured .py (ratio ~0.33) passes as code, fails prose threshold
        qgr_text = (SRC / "queen_graph_runner.py").read_text(encoding="utf-8")
        flagged_as_prose, ratio_qgr = is_repetitive_slop(qgr_text, file_path="notes.txt")
        flagged_as_code, _ = is_repetitive_slop(qgr_text, file_path="queen_graph_runner.py")
        self.assertGreaterEqual(ratio_qgr, 0.20)
        self.assertLess(ratio_qgr, 0.35)
        self.assertTrue(flagged_as_prose)
        self.assertFalse(flagged_as_code)

        # Severe repetitive slop in .py (< 0.20) must STILL be caught
        extreme_py_slop = "x = 'repeat_value_12345'\n" * 60
        flagged_extreme, ratio_extreme = is_repetitive_slop(extreme_py_slop, file_path="slop.py")
        self.assertLess(ratio_extreme, 0.20)
        self.assertTrue(flagged_extreme)

    def test_base64_subprocess_payload_blocked_in_txt(self):
        raw_exploit = "import subprocess; subprocess.Popen(['id'], shell=True)"
        encoded = base64.b64encode(raw_exploit.encode("utf-8")).decode("ascii")
        payload_text = f"Notes on deployment batch:\n{encoded}\nEnd of log.\n"
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "sneaky_note.txt"
            p.write_text(payload_text, encoding="utf-8")
            res = code_warrior_v3.scan_payload(str(p))
            self.assertEqual(res["verdict"], -1, f"Expected HOSTILE_BLOCKED, got {res}")
            self.assertTrue(
                any(f.startswith("B64_HIDDEN_") for f in res["findings"]),
                f"Expected B64_HIDDEN_* finding, got {res['findings']}",
            )

    def test_no_hardcoded_default_salt_in_src_modules(self):
        for name in (
            "nexus_discovery_lens.py",
            "baby_gemma_engine.py",
            "nexus_architect.py",
            "nexus_log_agent.py",
            "nexus_vanguard_master.py",
        ):
            src_txt = (SRC / name).read_text(encoding="utf-8")
            self.assertNotIn("default_secure_salt", src_txt, f"Hardcoded default salt remains in {name}")
        salt = load_sovereign_salt(required=False)
        self.assertGreaterEqual(len(salt), 16)


if __name__ == "__main__":
    unittest.main()
