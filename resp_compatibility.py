#!/usr/bin/env python3
"""resp-compatibility: Automated RESP2/RESP3 compatibility test suite for Redis & Valkey ecosystems."""

from __future__ import annotations

import argparse
import http.server
import json
import os
import shutil
import sys
from typing import Any, Dict, List

from resp_compat.report import generate_dashboard, load_result_files
from resp_compat.version import (
    REDIS_ALL_VERSIONS,
    REDIS_REPORT_VERSIONS,
    VALKEY_REPORT_VERSIONS,
)

EXAMPLE = """
Examples:

Run tests against local Redis (all versions):
    python3 resp_compatibility.py --testfile cts.json

Run tests for compatibility with Redis 8.6.0 and show failed cases:
    python3 resp_compatibility.py --testfile cts.json --specific-version 8.6.0 --show-failed

Run tests for compatibility with Valkey 9.2.0:
    python3 resp_compatibility.py --testfile cts.json --spec valkey --specific-version 9.2.0 --show-failed

Run tests against a Redis/Valkey Cluster and export JSON artifact:
    python3 resp_compatibility.py --testfile cts.json --host 127.0.0.1 --port 30001 --cluster \\
        --product ValkeyCluster --provider opensource --output-json results/valkey-cluster.json

Generate interactive HTML dashboard from config.yaml:
    python3 resp_compatibility.py --testfile cts.json --genhtml

Aggregate JSON results from multiple CI/Cloud jobs into a GitHub Pages dashboard:
    python3 resp_compatibility.py --report-from-dir results/ --output-dir html/
"""


def start_webserver(logdir: str, port: int = 8000) -> None:
    os.chdir(logdir)
    handler = http.server.SimpleHTTPRequestHandler
    httpd = http.server.HTTPServer(("", port), handler)
    print(f"Visit http://localhost:{port} for the report.")
    httpd.serve_forever()


def run_test_by_configfile(args: argparse.Namespace) -> None:
    import yaml

    from resp_compat.client import RespClientManager
    from resp_compat.runner import load_tests, run_suite

    try:
        with open(args.config, "r", encoding="utf-8") as f:
            configs = yaml.safe_load(f)
    except FileNotFoundError as exc:
        print(f"error {exc}", file=sys.stderr)
        sys.exit(1)

    logdir = args.output_dir or configs.get("Dir", "html")
    if os.path.exists(logdir):
        print(f"directory {logdir} already exists, will be deleted and renewed.")
        shutil.rmtree(logdir)
    os.makedirs(logdir, exist_ok=True)

    tests = load_tests(args.testfile)
    redis_versions = [str(v) for v in configs.get("SpecificVersion", REDIS_REPORT_VERSIONS)]
    valkey_versions = [str(v) for v in configs.get("ValkeyVersion", VALKEY_REPORT_VERSIONS)]

    raw_dir = os.path.join(logdir, "raw")
    os.makedirs(raw_dir, exist_ok=True)
    reports: List[Dict[str, Any]] = []

    for db_name, db_cfg in configs.get("Database", {}).items():
        if not db_cfg or not db_cfg.get("host") or not db_cfg.get("port"):
            print(f"[skip] {db_name}: host/port not configured")
            continue

        print(f"start test {db_name} ({db_cfg['host']}:{db_cfg['port']}, cluster={bool(db_cfg.get('cluster'))})")
        mgr = RespClientManager(
            host=str(db_cfg["host"]),
            port=int(db_cfg["port"]),
            password=db_cfg.get("password") or None,
            username=db_cfg.get("username") or None,
            ssl=bool(db_cfg.get("ssl", False)),
            cluster=bool(db_cfg.get("cluster", False)),
            cluster_proxy=bool(db_cfg.get("cluster_proxy", False)),
            socket_timeout=args.timeout,
        )
        try:
            mgr.connect(protocol=2)
        except Exception as exc:
            print(f"connect to {db_cfg['host']}:{db_cfg['port']} fail, skip {db_name}, error: {exc}")
            continue

        try:
            log_path = os.path.join(raw_dir, f"{db_name}.log")
            with open(log_path, "w", encoding="utf-8") as lf:
                report = run_suite(
                    mgr,
                    tests,
                    product=db_name,
                    display_name=db_cfg.get("display_name", db_name),
                    provider=db_cfg.get("provider", "opensource"),
                    configured_version=str(db_cfg.get("version", "latest")),
                    spec="all",
                    specific_version=None,
                    logfile=lf,
                    redis_versions=redis_versions,
                    valkey_versions=valkey_versions,
                )
            rep_dict = report.to_dict()
            reports.append(rep_dict)
            with open(os.path.join(raw_dir, f"{db_name}.json"), "w", encoding="utf-8") as jf:
                json.dump(rep_dict, jf, indent=2)
        finally:
            mgr.close()

    generate_dashboard(
        reports,
        logdir,
        existing_history_path=args.history_file,
        redis_versions=redis_versions,
        valkey_versions=valkey_versions,
    )
    print(f"Dashboard generated at {os.path.join(logdir, 'index.html')} ({len(reports)} databases).")
    if args.webserver:
        start_webserver(logdir)


def parse_args() -> argparse.Namespace:
    all_version_choices = sorted(
        set(REDIS_ALL_VERSIONS + VALKEY_REPORT_VERSIONS),
        key=lambda x: tuple(int(p) for p in x.split(".")),
    )
    parser = argparse.ArgumentParser(
        prog="resp_compatibility",
        description="Test whether a Redis/Valkey-compatible database conforms to RESP specs.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=EXAMPLE,
    )
    parser.add_argument("--host", help="target server host", default="127.0.0.1")
    parser.add_argument("--port", help="target server port", default=6379, type=int)
    parser.add_argument("--username", help="ACL username (optional)", default="")
    parser.add_argument("--password", help="server password", default="")
    parser.add_argument("--testfile", help="path to CTS JSON file (default: cts.json)", default="cts.json")
    parser.add_argument(
        "--spec",
        help="target specification track (default: redis; use 'all' for full multi-spec run)",
        choices=["redis", "valkey", "all"],
        default="redis",
    )
    parser.add_argument(
        "--specific-version",
        dest="specific_version",
        help="filter test cases up to a specific version",
        choices=all_version_choices,
    )
    parser.add_argument("--show-failed", dest="show_failed", help="show details of failed tests", default=False, action="store_true")
    parser.add_argument("--cluster", help="target server is a Redis/Valkey Cluster (direct cluster client)", default=False, action="store_true")
    parser.add_argument("--cluster-proxy", dest="cluster_proxy", help="target server is a proxy-mode Cluster (single endpoint, cluster test rules)", default=False, action="store_true")
    parser.add_argument("--ssl", help="enable TLS/SSL connection", default=False, action="store_true")
    parser.add_argument("--timeout", help="per-command socket timeout in seconds", type=float, default=10.0)
    parser.add_argument("--fail-on-error", dest="fail_on_error", help="exit with code 1 if any executed test fails", default=False, action="store_true")
    parser.add_argument("--product", help="product identifier for JSON report", default="Redis")
    parser.add_argument("--display-name", dest="display_name", help="human-friendly display name for report", default="")
    parser.add_argument("--provider", help="provider tag (opensource/custom/managed/aliyun/aws/azure/gcp/tencent/volcengine/huawei)", default="opensource")
    parser.add_argument("--configured-version", dest="configured_version", help="configured version label", default="latest")
    parser.add_argument("--output-json", dest="output_json", help="write structured JSON test result to file", default="")
    parser.add_argument("--genhtml", help="run all configured DBs in config.yaml and generate HTML dashboard", default=False, action="store_true")
    parser.add_argument("--config", help="path to config.yaml (used with --genhtml)", default="config.yaml")
    parser.add_argument("--report-from-dir", dest="report_from_dir", help="aggregate JSON result files from a directory into an HTML dashboard", default="")
    parser.add_argument("--output-dir", dest="output_dir", help="output directory for HTML dashboard", default="html")
    parser.add_argument("--history-file", dest="history_file", help="existing history.json to merge daily trends", default="")
    parser.add_argument("--fallback-data-json", dest="fallback_data_json", action="append", help="optional previous data.json snapshot(s) (newest first) to preserve missing cloud providers on transient failures", default=[])
    parser.add_argument("--webserver", help="start a local HTTP server to view the HTML report", default=False, action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.report_from_dir:
        reports = load_result_files(
            args.report_from_dir,
            fallback_data_json=args.fallback_data_json or None,
        )
        index_path = generate_dashboard(
            reports,
            args.output_dir,
            existing_history_path=args.history_file or None,
        )
        print(f"Aggregated {len(reports)} reports -> {index_path}")
        if args.webserver:
            start_webserver(args.output_dir)
        return

    if args.genhtml:
        run_test_by_configfile(args)
        return

    from resp_compat.client import RespClientManager
    from resp_compat.runner import load_tests, print_cli_summary, run_suite

    tests = load_tests(args.testfile)
    mgr = RespClientManager(
        host=args.host,
        port=args.port,
        password=args.password or None,
        username=args.username or None,
        ssl=args.ssl,
        cluster=args.cluster,
        cluster_proxy=args.cluster_proxy,
        socket_timeout=args.timeout,
    )
    mode_label = "cluster-proxy" if args.cluster_proxy else ("cluster" if args.cluster else "standalone")
    print(f"connecting to {args.host}:{args.port} use {mode_label} client")
    mgr.connect(protocol=2)
    try:
        # When exporting JSON without a specific_version, run spec='all' so both Redis & Valkey matrices are populated
        effective_spec = "all" if (args.output_json and not args.specific_version and args.spec == "redis") else args.spec
        report = run_suite(
            mgr,
            tests,
            product=args.product,
            display_name=args.display_name or args.product,
            provider=args.provider,
            configured_version=args.configured_version,
            spec=effective_spec,
            specific_version=args.specific_version,
        )
        failed_count = print_cli_summary(
            report,
            spec=effective_spec,
            specific_version=args.specific_version,
            show_failed=args.show_failed,
        )
        if args.output_json:
            out_dir = os.path.dirname(os.path.abspath(args.output_json))
            if out_dir:
                os.makedirs(out_dir, exist_ok=True)
            with open(args.output_json, "w", encoding="utf-8") as f:
                json.dump(report.to_dict(), f, indent=2)
            print(f"Wrote JSON report to {args.output_json}")
            print(
                "Compare interactively (private, browser-only): "
                "https://tair-opensource.github.io/resp-compatibility/ -> 'Compare Your DB'"
            )
        if args.fail_on_error and failed_count > 0:
            sys.exit(1)
    finally:
        mgr.close()


if __name__ == "__main__":
    main()
