#!/usr/bin/env python3
"""Run CTS tests against a JSON list of endpoints (e.g. from `terraform output -json endpoints`)."""

from __future__ import annotations

import argparse
import json
import os
import socket
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Dict, Tuple

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from resp_compat.client import RespClientManager
from resp_compat.runner import load_tests, run_suite


def wait_for_tcp(host: str, port: int, timeout_sec: int = 120) -> None:
    deadline = time.time() + timeout_sec
    last_err = None
    while time.time() < deadline:
        try:
            with socket.create_connection((host, int(port)), timeout=5):
                return
        except Exception as exc:
            last_err = exc
            time.sleep(1)
    raise TimeoutError(f"Endpoint {host}:{port} not reachable within {timeout_sec}s: {last_err}")


def run_one(ep: Dict[str, Any], tests: list, output_dir: str, wait_sec: int, cmd_timeout: float) -> Tuple[str, bool, str]:
    product = ep["product"]
    host = ep["host"]
    port = int(ep["port"])
    print(f"[{product}] Waiting for {host}:{port} ...", flush=True)
    try:
        wait_for_tcp(host, port, timeout_sec=wait_sec)
        mgr = RespClientManager(
            host=host,
            port=port,
            password=ep.get("password") or None,
            username=ep.get("username") or None,
            ssl=bool(ep.get("ssl", False)),
            cluster=bool(ep.get("cluster", False)),
            cluster_proxy=bool(ep.get("cluster_proxy", False)),
            socket_timeout=cmd_timeout,
            retries=5,
        )
        mgr.connect(protocol=2)
        try:
            log_path = os.path.join(output_dir, f"{product}.log")
            with open(log_path, "w", encoding="utf-8") as lf:
                report = run_suite(
                    mgr,
                    tests,
                    product=product,
                    display_name=ep.get("display_name", product),
                    provider=ep.get("provider", "custom"),
                    configured_version=str(ep.get("version", "latest")),
                    spec="all",
                    logfile=lf,
                )
            out_path = os.path.join(output_dir, f"{product}.json")
            with open(out_path, "w", encoding="utf-8") as jf:
                json.dump(report.to_dict(), jf, separators=(",", ":"))
            overall = report.summary["overall"]
            r72 = report.summary["redis"].get("7.2.0", {}).get("rate", 0.0)
            msg = (
                f"OK ({report.detected_version or report.configured_version}) — "
                f"overall {overall['passed']}/{overall['total']} ({overall['rate']:.2f}%), "
                f"Redis 7.2: {r72:.2f}% in {report.duration_sec:.1f}s"
            )
            print(f"[{product}] {msg}", flush=True)
            return product, True, msg
        finally:
            mgr.close()
    except Exception as exc:
        msg = f"FAILED: {type(exc).__name__}: {exc}"
        print(f"[{product}] {msg}", flush=True)
        return product, False, msg


def main() -> None:
    parser = argparse.ArgumentParser(description="Execute CTS against endpoints JSON file.")
    parser.add_argument("--endpoints", required=True, help="Path to endpoints JSON array")
    parser.add_argument("--testfile", default=os.path.join(REPO_ROOT, "cts.json"))
    parser.add_argument("--output-dir", required=True, help="Directory to store JSON result files")
    parser.add_argument("--wait-sec", type=int, default=120, help="TCP/DNS readiness timeout per endpoint")
    parser.add_argument("--timeout", type=float, default=5.0, help="Per-command socket timeout")
    parser.add_argument("--workers", type=int, default=8, help="Parallel worker count")
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)
    with open(args.endpoints, "r", encoding="utf-8") as f:
        endpoints = json.load(f)

    tests = load_tests(args.testfile)
    ok_count = 0
    with ThreadPoolExecutor(max_workers=max(1, min(args.workers, len(endpoints) or 1))) as pool:
        futs = [
            pool.submit(run_one, ep, tests, args.output_dir, args.wait_sec, args.timeout)
            for ep in endpoints
        ]
        for fut in as_completed(futs):
            _, ok, _ = fut.result()
            if ok:
                ok_count += 1

    print(f"Completed {ok_count}/{len(endpoints)} endpoints successfully.", flush=True)
    if ok_count == 0 and endpoints:
        sys.exit(1)


if __name__ == "__main__":
    main()
