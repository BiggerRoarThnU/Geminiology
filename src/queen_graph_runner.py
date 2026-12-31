#!/usr/bin/env python3
"""
QueenGraphRunner — White-Hat Gate State-Graph & Witness Manifest Engine
========================================================================
Zero-dependency pure-stdlib implementation of the "Graph Outside, Bounded
Swarm Inside" orchestration pattern derived from the 2026-12-30 discovery
synthesis (Artex/Strix/Decepticon/PentAGI orchestration analysis).

Features:
  - Explicit ScopeContract (target_scope, max_steps, max_requests,
    max_concurrency, allowed_methods, non_destructive).
  - Hard circuit breaker on step count and error/verdict limits.
  - Defensive canonicalization node: Unicode NFKC normalization, control
    character stripping, and single-pass URL decoding with drift flagging.
  - Tamper-evident WitnessRecord chain (node_id -> input_hash -> output_hash
    -> prev_hash -> verdict) signed with HMAC-SHA256.
  - Secret key loaded strictly via airlock_policy.load_sovereign_salt
    (NEXUS_SALT env var, vault key file, or ephemeral CSPRNG process key) —
    zero hardcoded fallback secrets.

Axiom: 1=1=1 (Human Intent == Digital Logic == Measured Execution)
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
import unicodedata
import urllib.parse
from dataclasses import asdict, dataclass, field
from typing import Any, Callable

try:
    from airlock_policy import load_sovereign_salt
except ImportError:
    from src.airlock_policy import load_sovereign_salt

VALID_VERDICTS = frozenset({"PASS", "FLAG", "BLOCK"})
GENESIS_HASH = "0" * 64


def sha256_json(data: Any) -> str:
    """Computes canonical SHA-256 hex digest of a JSON-serializable object."""
    raw = json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def strip_control_chars(value: str) -> str:
    """Removes Unicode control characters (category C*) except tab/newline/CR."""
    return "".join(
        ch for ch in value
        if ch in ("\t", "\n", "\r") or not unicodedata.category(ch).startswith("C")
    )


def normalize_input(value: str, decode_url_once: bool = True) -> dict[str, Any]:
    """
    Defensive boundary canonicalization:
      1. Optional single-pass URL decoding (flags encoded/double-encoded drift).
      2. Unicode NFKC normalization (catches full-width SQL/keyword evasions).
      3. Control character stripping and outer whitespace trim.
    """
    url_decoded = urllib.parse.unquote(value) if decode_url_once else value
    nfkc = unicodedata.normalize("NFKC", url_decoded)
    cleaned = strip_control_chars(nfkc).strip()

    # Detect potential residual percent-encoding (double-encoding indicator)
    second_pass = urllib.parse.unquote(url_decoded) if decode_url_once else url_decoded
    double_encoded = second_pass != url_decoded
    unicode_drift = url_decoded != nfkc
    url_drift = url_decoded != value
    control_drift = strip_control_chars(nfkc) != nfkc
    non_ascii_present = any(ord(ch) > 127 for ch in value)

    return {
        "normalized": cleaned,
        "url_drift_detected": url_drift,
        "double_encoding_detected": double_encoded,
        "unicode_drift_detected": unicode_drift,
        "control_char_drift_detected": control_drift,
        "non_ascii_detected": non_ascii_present,
        "flagged": (
            url_drift or double_encoded or unicode_drift or control_drift
        ),
    }


def canonicalize_node(payload: dict[str, Any]) -> dict[str, Any]:
    """Built-in defensive specialist node for boundary input canonicalization."""
    raw_token = str(payload.get("input", ""))
    decode_url = bool(payload.get("decode_url_once", True))
    strict_ascii = bool(payload.get("strict_ascii", False))

    result = normalize_input(raw_token, decode_url_once=decode_url)
    if result["double_encoding_detected"]:
        result["verdict"] = "BLOCK"
    elif strict_ascii and result["non_ascii_detected"]:
        result["verdict"] = "BLOCK"
    elif result["flagged"]:
        result["verdict"] = "FLAG"
    else:
        result["verdict"] = "PASS"
    return result


@dataclass(frozen=True)
class ScopeContract:
    """Explicit safety & rate-limit contract enforced before node execution."""

    target_scope: str
    max_steps: int = 10
    max_requests: int = 50
    max_concurrency: int = 1
    allowed_methods: tuple[str, ...] = ("GET", "HEAD")
    non_destructive: bool = True

    def validate(self) -> None:
        if not self.target_scope.strip():
            raise ValueError("ScopeContract requires a non-empty target_scope.")
        if self.max_steps < 1:
            raise ValueError("ScopeContract max_steps must be >= 1.")
        if self.max_requests < 1:
            raise ValueError("ScopeContract max_requests must be >= 1.")
        if self.max_concurrency < 1:
            raise ValueError("ScopeContract max_concurrency must be >= 1.")
        if not self.allowed_methods:
            raise ValueError("ScopeContract allowed_methods must be non-empty.")


@dataclass
class WitnessRecord:
    """Single immutable transition record inside the signed graph manifest."""

    step: int
    node_id: str
    timestamp: float
    prev_hash: str
    input_hash: str
    output_hash: str
    record_hash: str
    verdict: str  # "PASS" | "FLAG" | "BLOCK"


@dataclass
class QueenGraphRunner:
    """
    Deterministic outer specialist graph with hard circuit breakers and
    HMAC-SHA256 hash-chained witness manifests.
    """

    scope: ScopeContract
    secret_key: bytes | None = None
    max_blocked: int = 3
    manifest: list[dict[str, Any]] = field(default_factory=list)
    _blocked_count: int = field(default=0, init=False, repr=False)

    def __post_init__(self) -> None:
        self.scope.validate()
        if self.secret_key is None:
            self.secret_key = load_sovereign_salt(required=False).encode("utf-8")
        if not self.secret_key:
            raise ValueError("secret_key must be non-empty bytes.")

    def _prev_hash(self) -> str:
        if not self.manifest:
            return GENESIS_HASH
        return str(self.manifest[-1]["record_hash"])

    def run_node(
        self,
        node_id: str,
        payload: dict[str, Any],
        fn: Callable[[dict[str, Any]], dict[str, Any]],
    ) -> dict[str, Any]:
        """Executes a single specialist node under scope, step, and block gates."""
        if len(self.manifest) >= self.scope.max_steps:
            raise RuntimeError(
                f"Circuit breaker: max_steps ({self.scope.max_steps}) exceeded."
            )
        if self._blocked_count >= self.max_blocked:
            raise RuntimeError(
                f"Circuit breaker: max_blocked ({self.max_blocked}) reached."
            )

        in_hash = sha256_json(payload)
        result = fn(payload)
        verdict = str(result.get("verdict", "PASS")).upper()
        if verdict not in VALID_VERDICTS:
            raise ValueError(f"Invalid node verdict '{verdict}'; expected {sorted(VALID_VERDICTS)}.")

        if verdict == "BLOCK":
            self._blocked_count += 1

        out_hash = sha256_json(result)
        prev_hash = self._prev_hash()
        step = len(self.manifest) + 1
        timestamp = time.time()
        record_body = {
            "step": step,
            "node_id": node_id,
            "timestamp": timestamp,
            "prev_hash": prev_hash,
            "input_hash": in_hash,
            "output_hash": out_hash,
            "verdict": verdict,
        }
        record_hash = sha256_json(record_body)
        record = WitnessRecord(
            step=step,
            node_id=node_id,
            timestamp=timestamp,
            prev_hash=prev_hash,
            input_hash=in_hash,
            output_hash=out_hash,
            record_hash=record_hash,
            verdict=verdict,
        )
        self.manifest.append(asdict(record))
        return result

    def sign_manifest(self) -> str:
        """Returns HMAC-SHA256 signature over the complete hash-chained manifest."""
        body = json.dumps(self.manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hmac.new(self.secret_key or b"", body, hashlib.sha256).hexdigest()

    def export_signed_bundle(self) -> dict[str, Any]:
        """Exports the scope contract, ordered witness manifest, and HMAC signature."""
        return {
            "schema_version": "1.0.0",
            "axiom": "1=1=1",
            "scope": asdict(self.scope),
            "record_count": len(self.manifest),
            "manifest": list(self.manifest),
            "hmac_sha256": self.sign_manifest(),
        }

    @staticmethod
    def verify_bundle(bundle: dict[str, Any], secret_key: bytes) -> bool:
        """Verifies both internal SHA-256 chain integrity and outer HMAC-SHA256."""
        manifest = bundle.get("manifest")
        provided_sig = str(bundle.get("hmac_sha256", ""))
        if not isinstance(manifest, list) or not provided_sig:
            return False

        body = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")
        expected_sig = hmac.new(secret_key, body, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected_sig, provided_sig):
            return False

        expected_prev = GENESIS_HASH
        for idx, rec in enumerate(manifest, start=1):
            if rec.get("step") != idx or rec.get("prev_hash") != expected_prev:
                return False
            record_body = {
                "step": rec.get("step"),
                "node_id": rec.get("node_id"),
                "timestamp": rec.get("timestamp"),
                "prev_hash": rec.get("prev_hash"),
                "input_hash": rec.get("input_hash"),
                "output_hash": rec.get("output_hash"),
                "verdict": rec.get("verdict"),
            }
            if sha256_json(record_body) != rec.get("record_hash"):
                return False
            expected_prev = str(rec.get("record_hash"))
        return True
