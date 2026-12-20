#!/usr/bin/env python3
# ==============================================================================
# SovereignNexus LLC - Rotating Hash-Chained Audit Log & External Witness (v1.0)
# Architect: David John Niedzwiecki Jr. | SAM.gov UEI: K5DALREZFGH6 | CAGE: 1AQG5
# Axiom: 1=1=1 (Human Intent ≡ Digital Logic ≡ Bare-Metal Execution)
# Source Assimilation: 2026-12-19-Gemini chat log (hash).txt
# ==============================================================================
"""
Zero-dependency append-only SHA-256 hash-chained audit log with:
- Canonical JSON serialization (sort_keys=True, compact separators)
- Monthly segment rotation (audit_YYYY_MM.jsonl) preserving cross-file continuity
- Exclusive POSIX locking (fcntl.flock) and durability sync (os.fsync)
- Atomic checkpoint export with optional HMAC-SHA256 signing and fixity bindings
- Constant-time checkpoint verification (hmac.compare_digest)
- Lightweight external witness anchoring (FileWitnessAnchor) to detect truncation
  and full-chain historical rewrites
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import fcntl
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import sys
from typing import Any, Protocol


GENESIS_HASH = "GENESIS"
SEGMENT_PATTERN = re.compile(r"^audit_(\d{4})_(\d{2})\.jsonl$")


def canonical_json(data: dict[str, Any]) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def compute_entry_hash(record_without_hash: dict[str, Any]) -> str:
    return sha256_text(canonical_json(record_without_hash))


def compute_hmac_sha256(key_bytes: bytes, message: str) -> str:
    return hmac.new(key_bytes, message.encode("utf-8"), hashlib.sha256).hexdigest()


def segment_filename(dt: datetime) -> str:
    utc_dt = dt.astimezone(timezone.utc)
    return f"audit_{utc_dt.year:04d}_{utc_dt.month:02d}.jsonl"


def _load_hmac_key(key_env: str | None, key_file: str | None) -> bytes | None:
    if key_env:
        val = os.environ.get(key_env)
        if not val:
            raise ValueError(f"Environment variable {key_env} is empty or unset")
        return val.encode("utf-8")
    if key_file:
        data = Path(key_file).read_bytes().strip()
        if not data:
            raise ValueError(f"Key file {key_file} is empty")
        return data
    return None


@dataclass(frozen=True)
class VerificationResult:
    ok: bool
    checked_entries: int
    segments_checked: int
    last_index: int | None
    head_hash: str
    bad_segment: str | None
    bad_index: int | None
    reason: str | None


@dataclass(frozen=True)
class CheckpointVerificationResult:
    ok: bool
    log_ok: bool
    signature_ok: bool | None
    head_matches_log: bool
    checkpoint_head_hash: str | None
    log_head_hash: str
    checkpoint_entries: int | None
    log_entries: int
    reason: str | None


class RotatingHashAuditLog:
    """Append-only monthly-rotated JSONL audit log with SHA-256 hash chaining."""

    def __init__(self, log_dir: str | Path) -> None:
        self.log_dir = Path(log_dir)
        self.lock_path = self.log_dir / ".audit.lock"

    def _acquire_exclusive_lock(self):
        self.log_dir.mkdir(parents=True, exist_ok=True)
        lock_fh = self.lock_path.open("a+", encoding="utf-8")
        fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX)
        return lock_fh

    @staticmethod
    def _release_lock(lock_fh) -> None:
        try:
            fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)
        finally:
            lock_fh.close()

    def list_segments(self) -> list[Path]:
        if not self.log_dir.exists():
            return []
        matched: list[tuple[tuple[int, int], Path]] = []
        for entry in self.log_dir.iterdir():
            if not entry.is_file():
                continue
            m = SEGMENT_PATTERN.match(entry.name)
            if m:
                key = (int(m.group(1)), int(m.group(2)))
                matched.append((key, entry))
        matched.sort(key=lambda item: item[0])
        return [path for _, path in matched]

    @staticmethod
    def _read_segment(path: Path) -> list[dict[str, Any]]:
        if not path.exists():
            return []
        records: list[dict[str, Any]] = []
        with path.open("r", encoding="utf-8") as fh:
            for line_num, raw_line in enumerate(fh):
                line = raw_line.rstrip("\r\n")
                if not line:
                    continue
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise ValueError(
                        f"Malformed JSON in {path.name} line {line_num}: {exc}"
                    ) from exc
        return records

    def _find_latest_chain_tail(self, target_segment: Path) -> tuple[int, str]:
        """Return (next_global_index, prev_hash) prior to appending to target_segment."""
        if target_segment.exists():
            current_records = self._read_segment(target_segment)
            if current_records:
                last = current_records[-1]
                return int(last["index"]) + 1, str(last["entry_hash"])

        for seg in reversed(self.list_segments()):
            if seg == target_segment:
                continue
            seg_records = self._read_segment(seg)
            if seg_records:
                last = seg_records[-1]
                return int(last["index"]) + 1, str(last["entry_hash"])

        return 0, GENESIS_HASH

    def append(
        self,
        actor: str,
        event: str,
        details: dict[str, Any] | None = None,
        state_hash: str | None = None,
        timestamp_utc: datetime | None = None,
    ) -> dict[str, Any]:
        now_utc = (timestamp_utc or datetime.now(timezone.utc)).astimezone(timezone.utc)
        target_seg = self.log_dir / segment_filename(now_utc)

        lock_fh = self._acquire_exclusive_lock()
        try:
            next_index, prev_hash = self._find_latest_chain_tail(target_seg)

            payload: dict[str, Any] = {
                "index": next_index,
                "timestamp_utc": now_utc.isoformat(),
                "actor": actor,
                "event": event,
                "state_hash": state_hash,
                "details": details or {},
                "prev_hash": prev_hash,
            }
            entry_hash = compute_entry_hash(payload)
            full_record = {**payload, "entry_hash": entry_hash}

            line_out = canonical_json(full_record) + "\n"
            with target_seg.open("a", encoding="utf-8") as fh:
                fh.write(line_out)
                fh.flush()
                os.fsync(fh.fileno())

            return full_record
        finally:
            self._release_lock(lock_fh)

    def verify_all(self) -> VerificationResult:
        segments = self.list_segments()
        expected_index = 0
        expected_prev = GENESIS_HASH
        checked = 0
        last_index: int | None = None

        for seg_count, seg_path in enumerate(segments, start=1):
            try:
                records = self._read_segment(seg_path)
            except ValueError as exc:
                return VerificationResult(
                    ok=False,
                    checked_entries=checked,
                    segments_checked=seg_count,
                    last_index=last_index,
                    head_hash=expected_prev,
                    bad_segment=seg_path.name,
                    bad_index=expected_index,
                    reason=str(exc),
                )

            for rec in records:
                recorded_hash = rec.get("entry_hash")
                if not isinstance(recorded_hash, str):
                    return VerificationResult(
                        ok=False,
                        checked_entries=checked,
                        segments_checked=seg_count,
                        last_index=last_index,
                        head_hash=expected_prev,
                        bad_segment=seg_path.name,
                        bad_index=expected_index,
                        reason="Missing or non-string entry_hash",
                    )

                if rec.get("index") != expected_index:
                    return VerificationResult(
                        ok=False,
                        checked_entries=checked,
                        segments_checked=seg_count,
                        last_index=last_index,
                        head_hash=expected_prev,
                        bad_segment=seg_path.name,
                        bad_index=expected_index,
                        reason=f"Index mismatch: expected {expected_index}, got {rec.get('index')}",
                    )

                if rec.get("prev_hash") != expected_prev:
                    return VerificationResult(
                        ok=False,
                        checked_entries=checked,
                        segments_checked=seg_count,
                        last_index=last_index,
                        head_hash=expected_prev,
                        bad_segment=seg_path.name,
                        bad_index=expected_index,
                        reason="prev_hash chain broken (within or across monthly segments)",
                    )

                body = {k: v for k, v in rec.items() if k != "entry_hash"}
                if compute_entry_hash(body) != recorded_hash:
                    return VerificationResult(
                        ok=False,
                        checked_entries=checked,
                        segments_checked=seg_count,
                        last_index=last_index,
                        head_hash=expected_prev,
                        bad_segment=seg_path.name,
                        bad_index=expected_index,
                        reason="entry_hash mismatch (record modified)",
                    )

                last_index = expected_index
                expected_index += 1
                expected_prev = recorded_hash
                checked += 1

        return VerificationResult(
            ok=True,
            checked_entries=checked,
            segments_checked=len(segments),
            last_index=last_index,
            head_hash=expected_prev,
            bad_segment=None,
            bad_index=None,
            reason=None,
        )

    def export_checkpoint(
        self,
        out_path: str | Path,
        hmac_key: bytes | None = None,
        *,
        final_state_hash: str | None = None,
        artifact_fixity: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        result = self.verify_all()
        if not result.ok:
            raise RuntimeError(
                f"Cannot export checkpoint: verification failed at "
                f"{result.bad_segment}:{result.bad_index} ({result.reason})"
            )

        checkpoint_body: dict[str, Any] = {
            "verified_at_utc": datetime.now(timezone.utc).isoformat(),
            "checked_entries": result.checked_entries,
            "segments_checked": result.segments_checked,
            "last_index": result.last_index,
            "head_hash": result.head_hash,
            "segments": [p.name for p in self.list_segments()],
        }
        if final_state_hash is not None:
            checkpoint_body["final_state_hash"] = final_state_hash
        if artifact_fixity is not None:
            checkpoint_body["artifact_fixity"] = dict(sorted(artifact_fixity.items()))

        if hmac_key is not None:
            sig = compute_hmac_sha256(hmac_key, canonical_json(checkpoint_body))
            payload: dict[str, Any] = {
                **checkpoint_body,
                "signature": {
                    "alg": "HMAC-SHA256",
                    "value": sig,
                },
            }
        else:
            payload = {
                **checkpoint_body,
                "signature": None,
            }

        target = Path(out_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = target.with_suffix(target.suffix + ".tmp")
        with tmp_path.open("w", encoding="utf-8") as fh:
            fh.write(json.dumps(payload, indent=2) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, target)
        return payload

    def verify_checkpoint(
        self,
        checkpoint_path: str | Path,
        hmac_key: bytes | None = None,
        allow_unsigned: bool = False,
    ) -> CheckpointVerificationResult:
        log_res = self.verify_all()
        cp_file = Path(checkpoint_path)

        if not cp_file.exists():
            return CheckpointVerificationResult(
                ok=False,
                log_ok=log_res.ok,
                signature_ok=None,
                head_matches_log=False,
                checkpoint_head_hash=None,
                log_head_hash=log_res.head_hash,
                checkpoint_entries=None,
                log_entries=log_res.checked_entries,
                reason=f"Checkpoint file not found: {cp_file}",
            )

        try:
            cp_data = json.loads(cp_file.read_text(encoding="utf-8"))
        except Exception as exc:
            return CheckpointVerificationResult(
                ok=False,
                log_ok=log_res.ok,
                signature_ok=None,
                head_matches_log=False,
                checkpoint_head_hash=None,
                log_head_hash=log_res.head_hash,
                checkpoint_entries=None,
                log_entries=log_res.checked_entries,
                reason=f"Invalid checkpoint JSON: {exc}",
            )

        if not isinstance(cp_data, dict):
            return CheckpointVerificationResult(
                ok=False,
                log_ok=log_res.ok,
                signature_ok=None,
                head_matches_log=False,
                checkpoint_head_hash=None,
                log_head_hash=log_res.head_hash,
                checkpoint_entries=None,
                log_entries=log_res.checked_entries,
                reason="Checkpoint JSON root must be an object",
            )

        cp_head = cp_data.get("head_hash")
        cp_entries = cp_data.get("checked_entries")
        head_matches = (
            log_res.ok
            and isinstance(cp_head, str)
            and cp_head == log_res.head_hash
            and cp_entries == log_res.checked_entries
        )

        sig_block = cp_data.get("signature")
        signature_ok: bool | None = None

        if sig_block is None:
            if not allow_unsigned:
                signature_ok = False
        else:
            if not isinstance(sig_block, dict) or sig_block.get("alg") != "HMAC-SHA256":
                signature_ok = False
            elif hmac_key is None:
                signature_ok = False
            else:
                recorded_sig = sig_block.get("value")
                if not isinstance(recorded_sig, str):
                    signature_ok = False
                else:
                    body = {k: v for k, v in cp_data.items() if k != "signature"}
                    expected_sig = compute_hmac_sha256(hmac_key, canonical_json(body))
                    signature_ok = hmac.compare_digest(expected_sig, recorded_sig)

        reasons: list[str] = []
        if not log_res.ok:
            reasons.append(f"audit log invalid: {log_res.reason}")
        if log_res.ok and not head_matches:
            reasons.append(
                f"head mismatch (checkpoint head={cp_head}, entries={cp_entries}; "
                f"log head={log_res.head_hash}, entries={log_res.checked_entries})"
            )
        if sig_block is None and not allow_unsigned:
            reasons.append("checkpoint is unsigned (pass --allow-unsigned to accept)")
        elif signature_ok is False:
            reasons.append("HMAC-SHA256 signature check failed or missing key")

        ok = len(reasons) == 0
        return CheckpointVerificationResult(
            ok=ok,
            log_ok=log_res.ok,
            signature_ok=signature_ok,
            head_matches_log=head_matches,
            checkpoint_head_hash=cp_head if isinstance(cp_head, str) else None,
            log_head_hash=log_res.head_hash,
            checkpoint_entries=cp_entries if isinstance(cp_entries, int) else None,
            log_entries=log_res.checked_entries,
            reason="; ".join(reasons) if reasons else None,
        )


# ------------------------------------------------------------------------------
# EXTERNAL WITNESS ANCHORING (Truncation & Historical Rewrite Detection)
# ------------------------------------------------------------------------------

@dataclass(frozen=True)
class WitnessReceipt:
    stream_id: str
    witnessed_at_utc: str
    checked_entries: int
    last_index: int | None
    head_hash: str
    checkpoint_sha256: str
    receipt_hash: str


@dataclass(frozen=True)
class WitnessCheckResult:
    ok: bool
    witnessed_entries: int | None
    witnessed_head_hash: str | None
    reason: str | None


class WitnessBackend(Protocol):
    def record_checkpoint(self, stream_id: str, checkpoint: dict[str, Any]) -> WitnessReceipt:
        ...

    def latest_receipt(self, stream_id: str) -> WitnessReceipt | None:
        ...

    def find_receipt_at_index(self, stream_id: str, index: int) -> WitnessReceipt | None:
        ...


class FileWitnessAnchor:
    """
    Append-only witness log stored in a separate/external directory
    (e.g., an external T7 SSD mount, restricted path, or synced anchor folder).
    """

    def __init__(self, witness_dir: str | Path) -> None:
        self.witness_dir = Path(witness_dir)
        self.lock_path = self.witness_dir / ".witness.lock"

    def _stream_path(self, stream_id: str) -> Path:
        safe_name = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in stream_id)
        return self.witness_dir / f"witness_{safe_name}.jsonl"

    @staticmethod
    def _read_receipts(path: Path) -> list[WitnessReceipt]:
        if not path.exists():
            return []
        out: list[WitnessReceipt] = []
        with path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                out.append(WitnessReceipt(**json.loads(line)))
        return out

    def record_checkpoint(self, stream_id: str, checkpoint: dict[str, Any]) -> WitnessReceipt:
        self.witness_dir.mkdir(parents=True, exist_ok=True)
        path = self._stream_path(stream_id)
        lock_fh = self.lock_path.open("a+", encoding="utf-8")
        fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX)
        try:
            existing = self._read_receipts(path)
            checked_entries = int(checkpoint["checked_entries"])
            last_index = checkpoint.get("last_index")
            head_hash = str(checkpoint["head_hash"])

            if existing and checked_entries < existing[-1].checked_entries:
                raise ValueError(
                    f"Cannot anchor smaller entry count ({checked_entries}) than "
                    f"existing witness head ({existing[-1].checked_entries})"
                )

            cp_digest = sha256_text(canonical_json(checkpoint))
            body = {
                "stream_id": stream_id,
                "witnessed_at_utc": datetime.now(timezone.utc).isoformat(),
                "checked_entries": checked_entries,
                "last_index": last_index,
                "head_hash": head_hash,
                "checkpoint_sha256": cp_digest,
            }
            receipt_hash = sha256_text(canonical_json(body))
            receipt = WitnessReceipt(**body, receipt_hash=receipt_hash)

            with path.open("a", encoding="utf-8") as fh:
                fh.write(canonical_json(asdict(receipt)) + "\n")
                fh.flush()
                os.fsync(fh.fileno())

            return receipt
        finally:
            fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)
            lock_fh.close()

    def latest_receipt(self, stream_id: str) -> WitnessReceipt | None:
        receipts = self._read_receipts(self._stream_path(stream_id))
        return receipts[-1] if receipts else None

    def find_receipt_at_index(self, stream_id: str, index: int) -> WitnessReceipt | None:
        receipts = self._read_receipts(self._stream_path(stream_id))
        for r in reversed(receipts):
            if r.last_index == index:
                return r
        return None


def export_and_witness_checkpoint(
    audit_log: RotatingHashAuditLog,
    checkpoint_path: str | Path,
    witness: WitnessBackend,
    stream_id: str = "default",
    hmac_key: bytes | None = None,
    *,
    final_state_hash: str | None = None,
    artifact_fixity: dict[str, str] | None = None,
) -> tuple[dict[str, Any], WitnessReceipt]:
    checkpoint = audit_log.export_checkpoint(
        checkpoint_path,
        hmac_key=hmac_key,
        final_state_hash=final_state_hash,
        artifact_fixity=artifact_fixity,
    )
    receipt = witness.record_checkpoint(stream_id=stream_id, checkpoint=checkpoint)
    return checkpoint, receipt


def verify_against_witness(
    audit_log: RotatingHashAuditLog,
    checkpoint_path: str | Path,
    witness: WitnessBackend,
    stream_id: str = "default",
    hmac_key: bytes | None = None,
    allow_unsigned: bool = False,
) -> WitnessCheckResult:
    cp_check = audit_log.verify_checkpoint(
        checkpoint_path,
        hmac_key=hmac_key,
        allow_unsigned=allow_unsigned,
    )
    if not cp_check.ok:
        return WitnessCheckResult(
            ok=False,
            witnessed_entries=None,
            witnessed_head_hash=None,
            reason=f"Checkpoint verification failed: {cp_check.reason}",
        )

    latest = witness.latest_receipt(stream_id)
    if latest is None:
        return WitnessCheckResult(
            ok=False,
            witnessed_entries=None,
            witnessed_head_hash=None,
            reason=f"No witness receipts found for stream '{stream_id}'",
        )

    if cp_check.log_entries < latest.checked_entries:
        return WitnessCheckResult(
            ok=False,
            witnessed_entries=latest.checked_entries,
            witnessed_head_hash=latest.head_hash,
            reason=(
                f"Log truncation detected: log has {cp_check.log_entries} entries, "
                f"but witness anchored {latest.checked_entries} entries"
            ),
        )

    if latest.last_index is not None:
        all_records: list[dict[str, Any]] = []
        for seg in audit_log.list_segments():
            all_records.extend(audit_log._read_segment(seg))

        if latest.last_index >= len(all_records):
            return WitnessCheckResult(
                ok=False,
                witnessed_entries=latest.checked_entries,
                witnessed_head_hash=latest.head_hash,
                reason=f"Missing witnessed index {latest.last_index} in current log",
            )

        target_rec = all_records[latest.last_index]
        actual_hash_at_witnessed_idx = target_rec.get("entry_hash")
        if (
            target_rec.get("index") != latest.last_index
            or actual_hash_at_witnessed_idx != latest.head_hash
        ):
            return WitnessCheckResult(
                ok=False,
                witnessed_entries=latest.checked_entries,
                witnessed_head_hash=latest.head_hash,
                reason=(
                    f"Chain rewrite detected at index {latest.last_index}: "
                    f"expected {latest.head_hash}, found {actual_hash_at_witnessed_idx}"
                ),
            )

    return WitnessCheckResult(
        ok=True,
        witnessed_entries=latest.checked_entries,
        witnessed_head_hash=latest.head_hash,
        reason=None,
    )


# ------------------------------------------------------------------------------
# CLI INTERFACE
# ------------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="audit-log",
        description="Verify hash-chained audit segments and export/verify checkpoints.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    verify_p = sub.add_parser("verify", help="Verify all monthly audit segments")
    verify_p.add_argument("--log-dir", required=True, help="Directory containing audit_YYYY_MM.jsonl")

    cp_p = sub.add_parser(
        "checkpoint",
        help="Verify all segments and write a standalone or HMAC-signed checkpoint JSON",
    )
    cp_p.add_argument("--log-dir", required=True, help="Directory containing audit_YYYY_MM.jsonl")
    cp_p.add_argument("--out", required=True, help="Output path for checkpoint summary JSON")
    cp_p.add_argument("--hmac-key-env", help="Name of env var holding HMAC-SHA256 signing key")
    cp_p.add_argument("--hmac-key-file", help="Path to file holding HMAC-SHA256 signing key")

    vcp_p = sub.add_parser(
        "verify-checkpoint",
        help="Verify checkpoint HMAC signature and confirm head_hash matches the audit log",
    )
    vcp_p.add_argument("--log-dir", required=True, help="Directory containing audit_YYYY_MM.jsonl")
    vcp_p.add_argument("--checkpoint", required=True, help="Path to checkpoint JSON file")
    vcp_p.add_argument("--hmac-key-env", help="Name of env var holding HMAC-SHA256 signing key")
    vcp_p.add_argument("--hmac-key-file", help="Path to file holding HMAC-SHA256 signing key")
    vcp_p.add_argument(
        "--allow-unsigned",
        action="store_true",
        help="Allow checkpoints with signature=null when no HMAC signature is present",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    log = RotatingHashAuditLog(args.log_dir)

    if args.command == "verify":
        res = log.verify_all()
        print(json.dumps(asdict(res), indent=2))
        return 0 if res.ok else 1

    if args.command == "checkpoint":
        try:
            key = _load_hmac_key(args.hmac_key_env, args.hmac_key_file)
            cp = log.export_checkpoint(args.out, hmac_key=key)
        except Exception as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        print(json.dumps(cp, indent=2))
        return 0

    if args.command == "verify-checkpoint":
        try:
            key = _load_hmac_key(args.hmac_key_env, args.hmac_key_file)
            v_res = log.verify_checkpoint(
                args.checkpoint,
                hmac_key=key,
                allow_unsigned=args.allow_unsigned,
            )
        except Exception as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        print(json.dumps(asdict(v_res), indent=2))
        return 0 if v_res.ok else 1

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
