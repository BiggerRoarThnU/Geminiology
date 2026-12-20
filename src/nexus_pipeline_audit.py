#!/usr/bin/env python3
# ==============================================================================
# SovereignNexus LLC - Audited State-Transition Pipeline Runner (v1.0)
# Architect: David John Niedzwiecki Jr. | SAM.gov UEI: K5DALREZFGH6 | CAGE: 1AQG5
# Axiom: 1=1=1 (Human Intent ≡ Digital Logic ≡ Bare-Metal Execution)
# Source Assimilation: 2026-12-19-Gemini chat log (hash).txt
# ==============================================================================
"""
Deterministic state-transition hashing and CLI pipeline runner:
- hash_state(): canonical SHA-256 over dicts, lists, tuples, sorted sets, dataclasses
- @audited_transition: records before_state_hash, after_state_hash, state_changed,
  duration_ms, and optional *_FAILED events on exception
- run_pipeline(): multi-step runner with --state-in / --state-out, HMAC-signed
  checkpoint export + fail-fast verification (binding final_state_hash), and
  complete dry_run=True / --dry-run simulation with zero disk writes
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
from dataclasses import asdict, is_dataclass
import hashlib
import json
from pathlib import Path
import sys
import time
from typing import Any, ParamSpec, TypeVar

try:
    from nexus_hash_audit_log import RotatingHashAuditLog, _load_hmac_key
except ImportError:
    from src.nexus_hash_audit_log import RotatingHashAuditLog, _load_hmac_key


P = ParamSpec("P")
StateT = TypeVar("StateT")


def _normalize_for_hash(value: Any) -> Any:
    if is_dataclass(value) and not isinstance(value, type):
        return _normalize_for_hash(asdict(value))
    if isinstance(value, dict):
        return {str(k): _normalize_for_hash(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_normalize_for_hash(item) for item in value]
    if isinstance(value, set):
        normalized = [_normalize_for_hash(item) for item in value]
        return sorted(
            normalized,
            key=lambda x: json.dumps(x, sort_keys=True, separators=(",", ":")),
        )
    return value


def hash_state(state: Any) -> str:
    """Compute a deterministic SHA-256 hex digest for a state snapshot."""
    normalized = _normalize_for_hash(state)
    canonical = json.dumps(
        normalized,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=str,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def audited_transition(
    audit_log: RotatingHashAuditLog | None,
    actor: str,
    event_name: str,
    *,
    record_failures: bool = True,
    step_sink: list[dict[str, Any]] | None = None,
) -> Callable[[Callable[P, StateT]], Callable[P, StateT]]:
    """
    Wrap a state-transition function whose first argument is `state` and
    whose return value is `next_state`.

    When `audit_log` is None (dry-run mode), transitions still execute and
    compute SHA-256 hashes without touching disk; step summaries are appended
    to `step_sink` if provided.
    """

    def decorator(fn: Callable[P, StateT]) -> Callable[P, StateT]:
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> StateT:
            if not args:
                raise ValueError(
                    f"Transition '{fn.__name__}' expects 'state' as its first positional argument."
                )

            current_state = args[0]
            before_hash = hash_state(current_state)
            start = time.perf_counter()

            try:
                next_state = fn(*args, **kwargs)
            except Exception as exc:
                elapsed_ms = round((time.perf_counter() - start) * 1000, 3)
                fail_details = {
                    "transition": fn.__name__,
                    "before_state_hash": before_hash,
                    "after_state_hash": None,
                    "state_changed": False,
                    "duration_ms": elapsed_ms,
                    "error_type": type(exc).__name__,
                    "error": str(exc),
                }
                if record_failures:
                    if audit_log is not None:
                        audit_log.append(
                            actor=actor,
                            event=f"{event_name}_FAILED",
                            state_hash=before_hash,
                            details=fail_details,
                        )
                    if step_sink is not None:
                        step_sink.append({"event": f"{event_name}_FAILED", **fail_details})
                raise

            elapsed_ms = round((time.perf_counter() - start) * 1000, 3)
            after_hash = hash_state(next_state)
            changed = before_hash != after_hash
            details = {
                "transition": fn.__name__,
                "before_state_hash": before_hash,
                "after_state_hash": after_hash,
                "state_changed": changed,
                "duration_ms": elapsed_ms,
            }

            if audit_log is not None:
                audit_log.append(
                    actor=actor,
                    event=event_name,
                    state_hash=after_hash,
                    details=details,
                )
            if step_sink is not None:
                step_sink.append({"event": event_name, **details})

            return next_state

        wrapper.__name__ = fn.__name__
        wrapper.__doc__ = fn.__doc__
        return wrapper

    return decorator


def build_steps(
    log: RotatingHashAuditLog | None,
    actor: str,
    step_sink: list[dict[str, Any]] | None = None,
):
    @audited_transition(log, actor=actor, event_name="INGEST_BATCH", step_sink=step_sink)
    def ingest_batch(state: dict[str, Any], batch_id: str, items: int) -> dict[str, Any]:
        batches = list(state["batches"])
        batches.append(batch_id)
        return {
            **state,
            "batches": batches,
            "total_items": state["total_items"] + items,
        }

    @audited_transition(log, actor=actor, event_name="NORMALIZE_STATE", step_sink=step_sink)
    def normalize_state(state: dict[str, Any]) -> dict[str, Any]:
        return {
            **state,
            "batches": sorted(set(state["batches"])),
            "normalized": True,
        }

    @audited_transition(log, actor=actor, event_name="FINALIZE_RUN", step_sink=step_sink)
    def finalize_run(state: dict[str, Any]) -> dict[str, Any]:
        return {
            **state,
            "status": "completed",
        }

    return ingest_batch, normalize_state, finalize_run


def run_pipeline(
    log_dir: str | Path,
    checkpoint_path: str | Path,
    *,
    actor: str = "pipeline-cli",
    batches: list[tuple[str, int]] | None = None,
    state_in: str | Path | None = None,
    state_out: str | Path | None = None,
    hmac_key: bytes | None = None,
    allow_unsigned: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    log = None if dry_run else RotatingHashAuditLog(log_dir)
    steps: list[dict[str, Any]] = []
    ingest_batch, normalize_state, finalize_run = build_steps(log, actor, step_sink=steps)

    if state_in is not None:
        state: dict[str, Any] = json.loads(Path(state_in).read_text(encoding="utf-8"))
    else:
        state = {
            "batches": [],
            "total_items": 0,
            "normalized": False,
            "status": "initialized",
        }

    step_batches = batches if batches is not None else [("batch-01", 12), ("batch-02", 8)]

    for batch_id, count in step_batches:
        state = ingest_batch(state, batch_id, count)

    state = normalize_state(state)
    state = finalize_run(state)
    final_state_hash = hash_state(state)

    if dry_run:
        return {
            "dry_run": True,
            "final_state": state,
            "final_state_hash": final_state_hash,
            "steps": steps,
        }

    if state_out is not None:
        out_file = Path(state_out)
        out_file.parent.mkdir(parents=True, exist_ok=True)
        out_file.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")

    assert log is not None
    checkpoint = log.export_checkpoint(
        checkpoint_path,
        hmac_key=hmac_key,
        final_state_hash=final_state_hash,
    )
    verification = log.verify_checkpoint(
        checkpoint_path,
        hmac_key=hmac_key,
        allow_unsigned=allow_unsigned or hmac_key is None,
    )

    if not verification.ok:
        raise RuntimeError(f"Post-run checkpoint verification failed: {verification.reason}")

    return {
        "dry_run": False,
        "final_state": state,
        "final_state_hash": final_state_hash,
        "steps": steps,
        "checkpoint": checkpoint,
        "verification": asdict(verification),
    }


def _parse_batch_arg(raw: str) -> tuple[str, int]:
    if ":" not in raw:
        raise argparse.ArgumentTypeError(f"Invalid batch '{raw}'; expected '<id>:<count>'")
    batch_id, raw_count = raw.rsplit(":", 1)
    if not batch_id:
        raise argparse.ArgumentTypeError(f"Batch id cannot be empty in '{raw}'")
    try:
        count = int(raw_count)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"Batch count must be an integer in '{raw}'") from exc
    return batch_id, count


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="run-pipeline",
        description="Run a multi-step audited state pipeline, export a signed checkpoint, and verify it.",
    )
    parser.add_argument("--log-dir", required=True, help="Directory for monthly audit segments")
    parser.add_argument("--checkpoint", required=True, help="Output path for checkpoint JSON")
    parser.add_argument("--actor", default="pipeline-cli", help="Actor name recorded in audit entries")
    parser.add_argument(
        "--batch",
        action="append",
        type=_parse_batch_arg,
        dest="batches",
        help="Repeatable batch spec in '<id>:<count>' form (e.g. --batch b1:10 --batch b2:5)",
    )
    parser.add_argument("--state-in", help="Optional path to starting state JSON")
    parser.add_argument("--state-out", help="Optional path to write final state JSON")
    parser.add_argument("--hmac-key-env", help="Env var containing HMAC-SHA256 signing key")
    parser.add_argument("--hmac-key-file", help="File path containing HMAC-SHA256 signing key")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Compute final state and SHA-256 step hashes without writing any files",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        key = None if args.dry_run else _load_hmac_key(args.hmac_key_env, args.hmac_key_file)
        summary = run_pipeline(
            log_dir=args.log_dir,
            checkpoint_path=args.checkpoint,
            actor=args.actor,
            batches=args.batches,
            state_in=args.state_in,
            state_out=args.state_out,
            hmac_key=key,
            dry_run=args.dry_run,
        )
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
