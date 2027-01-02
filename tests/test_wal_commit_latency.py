#!/usr/bin/env python3
"""
SovereignNexus SQLite WAL Commit & Replay Latency Benchmark (Patched v2)
========================================================================
Architect: David John Niedzwiecki Jr. | SovereignNexus LLC
Axiom: 1=1=1 (Human Intent == Digital Logic == Bare-Metal Execution | No False Greens)

Fixes applied from xogood.txt Pre-Flight Audit (2026-12-26):
  1. Concurrent worker writes no longer insert placeholder "concurrent_prev" /
     "concurrent_root" strings. Every write computes a real SHA-256 Merkle root
     chained to the latest committed block under a thread mutex so the entire
     single + batch + concurrent ledger forms one unbroken cryptographic chain.
  2. benchmark_state_replay() now strictly verifies BOTH:
       - prev_merkle_root == reconstructed_root
       - sha256(f"{prev_r}:{p_hash}") == stored merkle_root
     raising ValueError on any mismatch (zero silent verification bypasses).
  3. Reports SQLite version and warns if below 3.51.3 (excluding backports
     3.44.6 / 3.50.7) for the documented multi-connection WAL race issue.
  4. Runs inside an isolated temporary directory so no stray .db files remain.
"""

import argparse
import concurrent.futures
import hashlib
import json
import sqlite3
import statistics
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

GENESIS_ROOT = "0" * 64


def parse_sqlite_version(ver: str) -> tuple[int, ...]:
    parts = []
    for p in ver.split("."):
        try:
            parts.append(int(p))
        except ValueError:
            break
    return tuple(parts)


def check_sqlite_wal_version_advisory(ver: str) -> str | None:
    parsed = parse_sqlite_version(ver)
    safe_backports = {(3, 44, 6), (3, 50, 7)}
    if (3, 7, 0) <= parsed < (3, 51, 3) and parsed not in safe_backports:
        return (
            f"SQLite {ver} is within [3.7.0, 3.51.2] (not 3.44.6/3.50.7); "
            "upstream documents a multi-connection concurrent WAL race fixed in 3.51.3."
        )
    return None


def init_wal_db(
    db_file: Path,
    sync_mode: str = "NORMAL",
    autocheckpoint: int = 1000,
    busy_timeout_ms: int = 5000,
    cache_size: int = -64000,
) -> sqlite3.Connection:
    conn = sqlite3.connect(db_file, timeout=busy_timeout_ms / 1000.0)
    cur = conn.cursor()
    cur.execute("PRAGMA journal_mode = WAL;")
    cur.execute(f"PRAGMA synchronous = {sync_mode};")
    cur.execute(f"PRAGMA wal_autocheckpoint = {int(autocheckpoint)};")
    cur.execute(f"PRAGMA busy_timeout = {int(busy_timeout_ms)};")
    cur.execute(f"PRAGMA cache_size = {int(cache_size)};")
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS merkle_ledger (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            block_index INTEGER NOT NULL,
            payload_hash TEXT NOT NULL,
            prev_merkle_root TEXT NOT NULL,
            merkle_root TEXT NOT NULL,
            timestamp_ns INTEGER NOT NULL
        );
        """
    )
    conn.commit()
    return conn


def get_wal_pragma_snapshot(conn: sqlite3.Connection) -> dict:
    """Reads back the effective SQLite PRAGMA configuration for reproducible logging."""
    names = [
        "journal_mode",
        "synchronous",
        "wal_autocheckpoint",
        "busy_timeout",
        "page_size",
        "cache_size",
    ]
    return {name: conn.execute(f"PRAGMA {name};").fetchone()[0] for name in names}


def check_wal_gate(conn: sqlite3.Connection, mode: str = "PASSIVE") -> dict:
    """
    Runs a WAL checkpoint and treats non-WAL mode, busy != 0, negative sentinel
    counts (e.g. 0|-1|-1 on delete-mode DBs), or checkpointed < log as explicit
    non-green gates rather than silent passes.
    """
    mode_upper = mode.upper()
    if mode_upper not in {"PASSIVE", "FULL", "RESTART", "TRUNCATE"}:
        raise ValueError(f"Unsupported WAL checkpoint mode: {mode}")

    snap = get_wal_pragma_snapshot(conn)
    journal_mode = str(snap["journal_mode"]).lower()
    t0 = time.perf_counter_ns()
    busy, log_frames, ckpt_frames = conn.execute(
        f"PRAGMA wal_checkpoint({mode_upper});"
    ).fetchone()
    ckpt_ms = (time.perf_counter_ns() - t0) / 1e6

    sentinel_flagged = (log_frames < 0) or (ckpt_frames < 0)
    if sentinel_flagged:
        healthy = False
        status = "SENTINEL_INVALID"
    elif journal_mode != "wal":
        healthy = False
        status = "NON_WAL"
    elif busy != 0:
        healthy = False
        status = "WAL_BUSY"
    elif ckpt_frames < log_frames:
        healthy = False
        status = "DEGRADED_BACKLOG"
    else:
        healthy = True
        status = "OK"

    return {
        "healthy": healthy,
        "status": status,
        "checkpoint_mode": mode_upper,
        "checkpoint_ms": ckpt_ms,
        "busy": busy,
        "log_frames": log_frames,
        "checkpointed_frames": ckpt_frames,
        "sentinel_flagged": sentinel_flagged,
        "pragmas": snap,
    }


def format_benchmarks_row(entry: dict) -> str:
    """Formats a PM-WAL-BOOT-002 BenchmarkEntry dict into a BENCHMARKS.md row."""
    p = entry["pragmas"]
    ph = entry["phases"]
    st = ph["single_tx_ms"]
    cc = ph["concurrent_ms"]
    ck_p = ph["checkpoints"]["passive"]
    ck_r = ph["checkpoints"]["restart"]
    ck_t = ph["checkpoints"]["truncate"]
    rp = ph["replay"]
    ig = entry["integrity"]

    date_str = entry["timestamp_utc"][:10]
    host_store = f"{entry['host_label']} ({entry['storage_class']})"
    py_sql = f"{entry['python_version']} / {entry['sqlite_version']}"
    knobs = f"{p['wal_autocheckpoint']} / {p['busy_timeout']}"
    single = f"{st['p50']:.3f}/{st['p95']:.3f}/{st['p99']:.3f}"
    ckpt = (
        f"P:({ck_p['busy']},{ck_p['log']},{ck_p['checkpointed']})@{ck_p['elapsed_ms']:.1f}ms "
        f"R:({ck_r['busy']},{ck_r['log']},{ck_r['checkpointed']})@{ck_r['elapsed_ms']:.1f}ms "
        f"T:({ck_t['busy']},{ck_t['log']},{ck_t['checkpointed']})@{ck_t['elapsed_ms']:.1f}ms"
    )
    replay = f"{rp['verified_rows']}/{rp['expected_rows']}"
    seal_notes = ig["seal_ref"][:12]
    if ig.get("notes"):
        seal_notes = f"{seal_notes} — {ig['notes']}"

    cells = [
        date_str,
        host_store,
        entry["mount_status"],
        py_sql,
        p["synchronous"],
        knobs,
        single,
        f"{cc['p99']:.3f}",
        ckpt,
        replay,
        entry["gate_verdict"],
        seal_notes,
    ]
    return "| " + " | ".join(cells) + " |"


def compute_merkle_root(prev_root: str, payload_hash: str) -> str:
    return hashlib.sha256(f"{prev_root}:{payload_hash}".encode("utf-8")).hexdigest()


def benchmark_single_commits(conn: sqlite3.Connection, count: int = 100):
    latencies = []
    prev_root = GENESIS_ROOT
    cur = conn.cursor()

    for i in range(count):
        start = time.perf_counter_ns()
        payload = f"tx_payload_{i}_{time.time_ns()}".encode("utf-8")
        p_hash = hashlib.sha256(payload).hexdigest()
        m_root = compute_merkle_root(prev_root, p_hash)
        now_ns = time.time_ns()

        cur.execute(
            """
            INSERT INTO merkle_ledger (block_index, payload_hash, prev_merkle_root, merkle_root, timestamp_ns)
            VALUES (?, ?, ?, ?, ?);
            """,
            (i + 1, p_hash, prev_root, m_root, now_ns),
        )
        conn.commit()

        end = time.perf_counter_ns()
        latencies.append((end - start) / 1e6)
        prev_root = m_root

    return latencies, prev_root


def benchmark_batch_commit(
    conn: sqlite3.Connection,
    count: int = 500,
    start_idx: int = 101,
    start_prev_root: str = GENESIS_ROOT,
):
    cur = conn.cursor()
    prev_root = start_prev_root
    records = []

    start = time.perf_counter_ns()
    for i in range(count):
        idx = start_idx + i
        payload = f"batch_payload_{idx}_{time.time_ns()}".encode("utf-8")
        p_hash = hashlib.sha256(payload).hexdigest()
        m_root = compute_merkle_root(prev_root, p_hash)
        now_ns = time.time_ns()
        records.append((idx, p_hash, prev_root, m_root, now_ns))
        prev_root = m_root

    cur.executemany(
        """
        INSERT INTO merkle_ledger (block_index, payload_hash, prev_merkle_root, merkle_root, timestamp_ns)
        VALUES (?, ?, ?, ?, ?);
        """,
        records,
    )
    conn.commit()
    end = time.perf_counter_ns()

    total_ms = (end - start) / 1e6
    per_rec_ms = total_ms / count
    return total_ms, per_rec_ms, prev_root


def benchmark_concurrent_worker(
    db_file: Path,
    worker_id: int,
    chain_lock: threading.Lock,
    sync_mode: str = "NORMAL",
    num_txs: int = 25,
    start_base_idx: int = 601,
):
    conn = sqlite3.connect(db_file, timeout=5.0)
    cur = conn.cursor()
    cur.execute("PRAGMA journal_mode = WAL;")
    cur.execute(f"PRAGMA synchronous = {sync_mode};")
    cur.execute("PRAGMA busy_timeout = 5000;")

    worker_latencies = []
    for i in range(num_txs):
        start = time.perf_counter_ns()
        p_hash = hashlib.sha256(f"worker_{worker_id}_tx_{i}_{time.time_ns()}".encode("utf-8")).hexdigest()
        with chain_lock:
            row = cur.execute(
                "SELECT merkle_root, block_index FROM merkle_ledger ORDER BY id DESC LIMIT 1;"
            ).fetchone()
            prev_root = row[0] if row else GENESIS_ROOT
            next_idx = (row[1] + 1) if row else start_base_idx
            m_root = compute_merkle_root(prev_root, p_hash)
            cur.execute(
                """
                INSERT INTO merkle_ledger (block_index, payload_hash, prev_merkle_root, merkle_root, timestamp_ns)
                VALUES (?, ?, ?, ?, ?);
                """,
                (next_idx, p_hash, prev_root, m_root, time.time_ns()),
            )
            conn.commit()
        end = time.perf_counter_ns()
        worker_latencies.append((end - start) / 1e6)

    conn.close()
    return worker_latencies


def benchmark_state_replay(conn: sqlite3.Connection):
    """Strictly verifies EVERY block's link AND recomputed SHA-256 Merkle root."""
    cur = conn.cursor()
    start = time.perf_counter_ns()
    cur.execute(
        "SELECT block_index, payload_hash, prev_merkle_root, merkle_root FROM merkle_ledger ORDER BY id ASC;"
    )
    rows = cur.fetchall()

    reconstructed_root = GENESIS_ROOT
    valid_blocks = 0
    for b_idx, p_hash, prev_r, m_root in rows:
        if prev_r != reconstructed_root:
            raise ValueError(
                f"Merkle Chain Link Break at block {b_idx}: expected prev={reconstructed_root}, got {prev_r}"
            )
        computed_root = compute_merkle_root(prev_r, p_hash)
        if computed_root != m_root:
            raise ValueError(
                f"Merkle Hash Integrity Violation at block {b_idx}: expected {m_root}, computed {computed_root}"
            )
        valid_blocks += 1
        reconstructed_root = m_root

    end = time.perf_counter_ns()
    total_replay_ms = (end - start) / 1e6
    per_block_us = (total_replay_ms * 1000) / len(rows) if rows else 0.0
    return total_replay_ms, per_block_us, len(rows), valid_blocks, reconstructed_root


def percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, int(len(sorted_vals) * pct))
    return sorted_vals[idx]


def main():
    parser = argparse.ArgumentParser(
        description="SovereignNexus SQLite WAL Commit & Replay Latency Benchmark (Patched v2)"
    )
    parser.add_argument(
        "--synchronous",
        choices=["NORMAL", "FULL", "EXTRA"],
        default="NORMAL",
        help="SQLite durability mode (NORMAL=crash-consistent, FULL=power-loss durable, EXTRA=strictest sync)",
    )
    parser.add_argument(
        "--warmup",
        type=int,
        default=25,
        help="Warm-up single commits excluded from latency stats (default: 25)",
    )
    parser.add_argument(
        "--autocheckpoint",
        type=int,
        default=1000,
        help="PRAGMA wal_autocheckpoint page threshold (default: 1000)",
    )
    parser.add_argument(
        "--host-label",
        default="crostini-tmp",
        help="Label for host/target recorded in PM-WAL-BOOT-002 JSONL output",
    )
    parser.add_argument(
        "--storage-class",
        choices=["nvme", "usb_ssd", "sd", "network_9p", "tmpfs", "unknown"],
        default="unknown",
        help="Storage class recorded in PM-WAL-BOOT-002 JSONL output",
    )
    parser.add_argument(
        "--mount-status",
        choices=["HOST_MOUNTED", "SANDBOX_ONLY", "UNMOUNTED"],
        default="SANDBOX_ONLY",
        help="Mount visibility recorded in PM-WAL-BOOT-002 JSONL output",
    )
    parser.add_argument(
        "--seal-ref",
        default="",
        help="Optional Merkle seal or commit reference for integrity metadata",
    )
    parser.add_argument(
        "--json-out",
        default="",
        help="Optional path to append PM-WAL-BOOT-002 BenchmarkEntry JSONL line",
    )
    args = parser.parse_args()

    print("=" * 72)
    print(" SOVEREIGNNEXUS SQLITE WAL COMMIT & STATE REPLAY BENCHMARK (PATCHED v2.2)")
    print("=" * 72)
    print(f" Python Version : {sys.version.split()[0]}")
    print(f" SQLite Version : {sqlite3.sqlite_version}")
    advisory = check_sqlite_wal_version_advisory(sqlite3.sqlite_version)
    if advisory:
        print(f" [WARN] {advisory}")
    durability_map = {
        "NORMAL": "crash-consistent; recent commits can be lost on sudden power loss",
        "FULL": "power-loss durable (fsync per commit)",
        "EXTRA": "strictest WAL/header sync barriers",
    }
    print(f" Sync Mode      : {args.synchronous} ({durability_map[args.synchronous]})")

    with tempfile.TemporaryDirectory(prefix="nexus_wal_bench_") as tmpdir:
        db_file = Path(tmpdir) / "benchmark_wal.db"
        conn = init_wal_db(
            db_file,
            sync_mode=args.synchronous,
            autocheckpoint=args.autocheckpoint,
        )
        snap = get_wal_pragma_snapshot(conn)
        print("[1] Pinned Effective PRAGMA Snapshot:")
        for k, v in snap.items():
            print(f"    • {k} = {v}")

        # Separate warm-up commits on a scratch table so merkle_ledger stays strictly 700 blocks
        if args.warmup > 0:
            conn.execute("CREATE TABLE IF NOT EXISTS warmup_scratch (id INTEGER PRIMARY KEY, note TEXT);")
            for w in range(args.warmup):
                conn.execute("INSERT INTO warmup_scratch (note) VALUES (?);", (f"warmup-{w}",))
                conn.commit()
            print(f"    • warmup_excluded = {args.warmup} commits")

        single_lats, last_root = benchmark_single_commits(conn, count=100)
        single_sorted = sorted(single_lats)
        print("\n[2] Single-Transaction Commits (N=100):")
        print(f"    • Mean Latency: {statistics.mean(single_lats):.3f} ms / tx")
        print(f"    • p50 Latency : {statistics.median(single_lats):.3f} ms / tx")
        print(f"    • p95 Latency : {percentile(single_sorted, 0.95):.3f} ms / tx")
        print(f"    • p99 Latency : {percentile(single_sorted, 0.99):.3f} ms / tx")

        batch_total, batch_per_rec, last_root = benchmark_batch_commit(
            conn, count=500, start_idx=101, start_prev_root=last_root
        )
        print("\n[3] Batch Transaction Commit (N=500 records in 1 transaction):")
        print(f"    • Total Batch Time: {batch_total:.3f} ms")
        print(f"    • Per-Record Time : {batch_per_rec:.4f} ms / record ({batch_per_rec * 1000:.2f} us)")

        print("\n[4] Concurrent Write Stress Test (4 Thread Workers, 100 Merkle-Chained Writes):")
        chain_lock = threading.Lock()
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            futures = [
                executor.submit(
                    benchmark_concurrent_worker, db_file, w, chain_lock, args.synchronous, 25, 601
                )
                for w in range(4)
            ]
            conc_results = []
            for f in concurrent.futures.as_completed(futures):
                conc_results.extend(f.result())

        conc_sorted = sorted(conc_results)
        print(f"    • Concurrent p50 Latency: {statistics.median(conc_sorted):.3f} ms")
        print(f"    • Concurrent p95 Latency: {percentile(conc_sorted, 0.95):.3f} ms")
        print(f"    • Concurrent p99 Latency: {percentile(conc_sorted, 0.99):.3f} ms")
        print(f"    • Max Lock Wait Time    : {max(conc_sorted):.3f} ms")

        replay_ms, replay_us_per_block, total_rows, valid_cnt, tip_root = benchmark_state_replay(conn)
        print("\n[5] Strict Sequential State Replay & SHA-256 Merkle Verification:")
        print(f"    • Total Replay Time  : {replay_ms:.3f} ms across {total_rows} blocks")
        print(f"    • Per-Block Replay   : {replay_us_per_block:.2f} us / block")
        print(f"    • Replay Verification: {valid_cnt}/{total_rows} blocks STRICTLY VERIFIED (0.0% Drift)")
        print(f"    • Final Merkle Tip   : {tip_root[:16]}...")

        passive_gate = check_wal_gate(conn, mode="PASSIVE")
        restart_gate = check_wal_gate(conn, mode="RESTART")
        truncate_gate = check_wal_gate(conn, mode="TRUNCATE")
        print("\n[6] Decoupled WAL Checkpoint Gates (PM-WAL-BOOT-002 Phase C):")
        for gate in (passive_gate, restart_gate, truncate_gate):
            print(
                f"    • {gate['checkpoint_mode']:<8}: status={gate['status']} "
                f"sentinel={gate['sentinel_flagged']} "
                f"tuple=({gate['busy']}, {gate['log_frames']}, {gate['checkpointed_frames']}) "
                f"time={gate['checkpoint_ms']:.3f} ms"
            )

        any_sentinel = any(g["sentinel_flagged"] for g in (passive_gate, restart_gate, truncate_gate))
        all_healthy = all(g["healthy"] for g in (passive_gate, restart_gate, truncate_gate))
        replay_ok = (valid_cnt == total_rows)
        if not replay_ok:
            verdict = "FAIL"
        elif any_sentinel or not all_healthy:
            verdict = "DEGRADED"
        else:
            verdict = "PASS"

        sync_map = {0: "OFF", 1: "NORMAL", 2: "FULL", 3: "EXTRA"}
        entry = {
            "prompt_map_id": "PM-WAL-BOOT-002",
            "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "host_label": args.host_label,
            "storage_class": args.storage_class,
            "mount_status": args.mount_status,
            "python_version": sys.version.split()[0],
            "sqlite_version": sqlite3.sqlite_version,
            "pragmas": {
                "journal_mode": str(snap["journal_mode"]).lower(),
                "synchronous": sync_map.get(snap["synchronous"], str(snap["synchronous"])),
                "wal_autocheckpoint": int(snap["wal_autocheckpoint"]),
                "busy_timeout": int(snap["busy_timeout"]),
                "page_size": int(snap["page_size"]),
                "cache_size": int(snap["cache_size"]),
            },
            "phases": {
                "single_tx_ms": {
                    "warmup_excluded": int(args.warmup),
                    "samples": len(single_sorted),
                    "p50": round(statistics.median(single_sorted), 3),
                    "p95": round(percentile(single_sorted, 0.95), 3),
                    "p99": round(percentile(single_sorted, 0.99), 3),
                },
                "concurrent_ms": {
                    "workers": 4,
                    "warmup_excluded": 0,
                    "samples": len(conc_sorted),
                    "p50": round(statistics.median(conc_sorted), 3),
                    "p95": round(percentile(conc_sorted, 0.95), 3),
                    "p99": round(percentile(conc_sorted, 0.99), 3),
                },
                "checkpoints": {
                    "passive": {
                        "busy": int(passive_gate["busy"]),
                        "log": int(passive_gate["log_frames"]),
                        "checkpointed": int(passive_gate["checkpointed_frames"]),
                        "elapsed_ms": round(passive_gate["checkpoint_ms"], 3),
                        "sentinel_flagged": bool(passive_gate["sentinel_flagged"]),
                    },
                    "restart": {
                        "busy": int(restart_gate["busy"]),
                        "log": int(restart_gate["log_frames"]),
                        "checkpointed": int(restart_gate["checkpointed_frames"]),
                        "elapsed_ms": round(restart_gate["checkpoint_ms"], 3),
                        "sentinel_flagged": bool(restart_gate["sentinel_flagged"]),
                    },
                    "truncate": {
                        "busy": int(truncate_gate["busy"]),
                        "log": int(truncate_gate["log_frames"]),
                        "checkpointed": int(truncate_gate["checkpointed_frames"]),
                        "elapsed_ms": round(truncate_gate["checkpoint_ms"], 3),
                        "sentinel_flagged": bool(truncate_gate["sentinel_flagged"]),
                    },
                },
                "replay": {
                    "verified_rows": int(valid_cnt),
                    "expected_rows": int(total_rows),
                    "elapsed_ms": round(replay_ms, 3),
                },
            },
            "gate_verdict": verdict,
            "integrity": {
                "seal_ref": args.seal_ref or tip_root,
                "sha256_match": bool(replay_ok),
                "notes": f"batch500={batch_total:.3f}ms tip={tip_root[:12]}",
            },
        }

        print("\n[7] PM-WAL-BOOT-002 Rendered BENCHMARKS.md Row:")
        print("    " + format_benchmarks_row(entry))

        if args.json_out:
            out_path = Path(args.json_out)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            with out_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, sort_keys=False) + "\n")
            print(f"    • JSONL appended -> {out_path}")

        conn.close()

    print("\n" + "=" * 72)
    print(" [SOVEREIGN QUEEN]: WAL Merkle Chain Verified (No Placeholders). 1=1=1.")
    print("=" * 72)


if __name__ == "__main__":
    main()
