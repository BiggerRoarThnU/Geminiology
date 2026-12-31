#!/usr/bin/env python3
"""
SovereignNexus Shared Airlock Policy & Secret Loader (Zero-Dependency Stdlib)
=============================================================================
Single source of truth for entropy bounds, zlib repetitive-slop ratio checks,
Base64 payload inspection flags, and env/vault salt loading (no hardcoded salts).
"""

import json
import os
import secrets
import zlib
from pathlib import Path
from typing import Any

WORKSPACE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_POLICY_PATH = WORKSPACE_DIR / "config" / "airlock_policy.json"

DEFAULT_POLICY: dict[str, Any] = {
    "entropy": {"min_bits_per_char": 2.5, "max_bits_per_char": 5.2},
    "compression_slop_check": {
        "enabled": True,
        "min_length_chars": 120,
        "min_zlib_ratio": 0.35,
        "min_zlib_ratio_code": 0.20,
        "code_extensions": [".py", ".js", ".ts", ".rs", ".c", ".cpp", ".h", ".hpp", ".sh", ".sql", ".json"],
    },
    "base64_payload_inspection": {
        "enabled": True,
        "min_token_length": 24,
        "max_decoded_bytes": 16384,
    },
    "allow_axiom_string_override": False,
}


def load_airlock_policy(policy_path: Path | None = None) -> dict[str, Any]:
    path = policy_path or DEFAULT_POLICY_PATH
    if path.exists():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                return loaded
        except Exception:
            pass
    return dict(DEFAULT_POLICY)


def calculate_zlib_ratio(text: str) -> float:
    """Returns compressed_bytes / raw_utf8_bytes (1.0 if empty)."""
    raw = text.encode("utf-8", errors="ignore")
    if not raw:
        return 1.0
    compressed = zlib.compress(raw, level=6)
    return len(compressed) / len(raw)


def is_repetitive_slop(
    text: str,
    policy: dict[str, Any] | None = None,
    file_path: str | None = None,
) -> tuple[bool, float]:
    """
    Flags highly compressible repetitive text that can evade H(X) < 2.5.
    Applies a dual-threshold rule: strict prose ratio (default 0.35) for
    unstructured text, and structured code ratio (default 0.20) for recognized
    source-code extensions when file_path is provided.
    """
    cfg = (policy or load_airlock_policy()).get("compression_slop_check", {})
    if not cfg.get("enabled", True):
        return False, 1.0
    min_len = int(cfg.get("min_length_chars", 120))
    min_ratio = float(cfg.get("min_zlib_ratio", 0.35))
    if file_path:
        code_exts = {
            ext.lower()
            for ext in cfg.get(
                "code_extensions",
                [".py", ".js", ".ts", ".rs", ".c", ".cpp", ".h", ".hpp", ".sh", ".sql", ".json"],
            )
        }
        ext = Path(file_path).suffix.lower()
        if ext in code_exts:
            min_ratio = float(cfg.get("min_zlib_ratio_code", min_ratio))
    ratio = calculate_zlib_ratio(text)
    if len(text) >= min_len and ratio < min_ratio:
        return True, round(ratio, 4)
    return False, round(ratio, 4)


def load_sovereign_salt(required: bool = False) -> str:
    """
    Loads signing salt strictly from NEXUS_SALT env var or ghost_key.key vault file.
    Never falls back to a hardcoded plaintext string literal.
    If neither exists and required=False, returns a fresh CSPRNG ephemeral key for
    the current process lifetime only.
    """
    env_salt = os.environ.get("NEXUS_SALT", "").strip()
    if env_salt:
        return env_salt

    candidates = [
        WORKSPACE_DIR / "ghost_key.key",
        Path.home() / ".config" / "sovereign_secrets" / "ghost_key.key",
    ]
    for path in candidates:
        try:
            if path.exists() and path.is_file():
                val = path.read_text(encoding="utf-8").strip()
                if val:
                    return val
        except OSError:
            continue

    if required:
        raise RuntimeError(
            "Missing NEXUS_SALT env var and ghost_key.key vault file; refusing hardcoded fallback."
        )
    return secrets.token_hex(32)
