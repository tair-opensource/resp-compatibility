"""Single-pass compatibility test execution engine with multi-spec aggregation."""

from __future__ import annotations

import datetime
import json
import sys
import time
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, TextIO

from resp_compat.client import RespClientManager
from resp_compat.matchers import (
    is_error_matcher,
    match_error,
    match_result,
    split_cmd_as_list,
    trans_cmd_to_binary,
)
from resp_compat.version import (
    REDIS_REPORT_VERSIONS,
    VALKEY_REPORT_VERSIONS,
    get_test_since,
    parse_version,
    test_applies,
)

# Commands that alter connection state (close socket or enter pubsub mode)
_STATEFUL_RESET_COMMANDS = {
    "quit",
    "subscribe",
    "psubscribe",
    "ssubscribe",
    "reset",
    "multi",
    "client",
}


@dataclass
class CaseExecution:
    name: str
    category: str
    since: str
    spec: str
    valkey_since: Optional[str]
    tags: Optional[str]
    protocol: int
    status: str  # "passed" | "failed" | "skipped"
    duration_ms: float = 0.0
    reason: Optional[str] = None
    failed_command: Optional[str] = None
    commands: List[str] = field(default_factory=list)


@dataclass
class SuiteRunReport:
    product: str
    display_name: str
    provider: str  # "opensource" | "aliyun" | "aws" | "azure" | "gcp" | "tencent" | "huawei" | "custom"
    mode: str  # "standalone" | "cluster"
    configured_version: str
    detected_version: Optional[str]
    server_info: Dict[str, Any]
    timestamp_utc: str
    duration_sec: float
    cases: List[CaseExecution]
    summary: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "product": self.product,
            "display_name": self.display_name,
            "provider": self.provider,
            "mode": self.mode,
            "configured_version": self.configured_version,
            "detected_version": self.detected_version,
            "server_info": self.server_info,
            "timestamp_utc": self.timestamp_utc,
            "duration_sec": round(self.duration_sec, 3),
            "summary": self.summary,
            "cases": [asdict(c) for c in self.cases],
        }


def compute_summaries(
    cases: List[CaseExecution],
    cluster: bool,
    redis_versions: Optional[List[str]] = None,
    valkey_versions: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Compute cumulative compatibility rates across Redis versions, Valkey versions, and categories."""
    r_versions = redis_versions or REDIS_REPORT_VERSIONS
    v_versions = valkey_versions or VALKEY_REPORT_VERSIONS

    def calc_spec(spec_name: str, versions: List[str]) -> Dict[str, Dict[str, Any]]:
        out: Dict[str, Dict[str, Any]] = {}
        for ver in versions:
            total = passed = failed = 0
            for c in cases:
                if c.status == "skipped":
                    continue
                fake_test = {
                    "since": c.since,
                    "spec": c.spec,
                    "valkey_since": c.valkey_since,
                    "tags": c.tags,
                }
                applies, _ = test_applies(
                    fake_test, cluster=cluster, spec=spec_name, specific_version=ver
                )
                if not applies:
                    continue
                total += 1
                if c.status == "passed":
                    passed += 1
                else:
                    failed += 1
            rate = round((passed / total * 100.0), 2) if total > 0 else 0.0
            out[ver] = {
                "total": total,
                "passed": passed,
                "failed": failed,
                "rate": rate,
            }
        return out

    categories: Dict[str, Dict[str, Any]] = {}
    for c in cases:
        if c.status == "skipped":
            continue
        cat = c.category or "other"
        bucket = categories.setdefault(cat, {"total": 0, "passed": 0, "failed": 0})
        bucket["total"] += 1
        if c.status == "passed":
            bucket["passed"] += 1
        else:
            bucket["failed"] += 1
    for cat, bucket in categories.items():
        bucket["rate"] = round((bucket["passed"] / bucket["total"] * 100.0), 2) if bucket["total"] else 0.0

    executed = [c for c in cases if c.status != "skipped"]
    total_passed = sum(1 for c in executed if c.status == "passed")
    total_failed = len(executed) - total_passed

    return {
        "overall": {
            "total": len(executed),
            "passed": total_passed,
            "failed": total_failed,
            "skipped": len(cases) - len(executed),
            "rate": round((total_passed / len(executed) * 100.0), 2) if executed else 0.0,
        },
        "redis": calc_spec("redis", r_versions),
        "valkey": calc_spec("valkey", v_versions),
        "categories": dict(sorted(categories.items())),
    }


def load_tests(testfile: str) -> List[Dict[str, Any]]:
    with open(testfile, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError(f"Test file {testfile} must contain a JSON array")
    return data


def _needs_reset_after(commands: List[str]) -> bool:
    for cmd in commands:
        parts = cmd.strip().split(None, 1)
        if parts and parts[0].lower() in _STATEFUL_RESET_COMMANDS:
            return True
    return False


def _needs_flush_all_after(commands: List[str]) -> bool:
    for cmd in commands:
        if not cmd:
            continue
        parts = cmd.strip().split(None, 1)
        if parts and parts[0].lower() in ("select", "move", "swapdb", "copy"):
            return True
    return False


def execute_single_test(
    mgr: RespClientManager,
    test: Dict[str, Any],
    *,
    cluster: bool = False,
    spec: str = "all",
    specific_version: Optional[str] = None,
    provider: str = "opensource",
    logfile: Optional[TextIO] = None,
    flush_all: bool = False,
) -> CaseExecution:
    name = test["name"]
    category = test.get("category", "other")
    since = test.get("since", "1.0.0")
    test_spec = test.get("spec", "both")
    valkey_since = test.get("valkey_since")
    tags = test.get("tags")
    protocol = 3 if test.get("resp3") else 2
    commands = test.get("command", [])
    expected_results = test.get("result", [])

    out = logfile or sys.stdout
    applies, skip_reason = test_applies(
        test,
        cluster=cluster,
        spec=spec,
        specific_version=specific_version,
        provider=provider,
    )
    if not applies:
        print(f"test: {name} {skip_reason}", file=out)
        return CaseExecution(
            name=name,
            category=category,
            since=since,
            spec=test_spec,
            valkey_since=valkey_since,
            tags=tags if isinstance(tags, str) else None,
            protocol=protocol,
            status="skipped",
            reason=skip_reason,
            commands=commands,
        )

    t0 = time.perf_counter()
    print(f"test: {name}", end=" ", file=out)

    # Flush DB before test (ignore transient/dead-server errors here so the
    # test execution path below records the connection error cleanly)
    try:
        mgr.safe_flush(flush_all=flush_all)
    except Exception:
        pass

    use_binary = bool(test.get("command_binary"))
    use_sort = bool(test.get("sort_result"))
    use_float = bool(test.get("float_result"))
    tolerance = float(test.get("float_tolerance", 0.01))

    try:
        client = mgr.get_client(protocol=protocol)
    except Exception as exc:
        elapsed = (time.perf_counter() - t0) * 1000.0
        reason = f"protocol={protocol} connect error: {exc}"
        print("failed", file=out)
        return CaseExecution(
            name=name,
            category=category,
            since=since,
            spec=test_spec,
            valkey_since=valkey_since,
            tags=tags if isinstance(tags, str) else None,
            protocol=protocol,
            status="failed",
            duration_ms=round(elapsed, 2),
            reason=reason,
            failed_command=commands[0] if commands else None,
            commands=commands,
        )

    reset_needed = _needs_reset_after(commands)

    try:
        for idx, raw_cmd in enumerate(commands):
            if use_binary:
                bin_cmd = trans_cmd_to_binary(raw_cmd)
                tcmd = split_cmd_as_list(bin_cmd, True)
            else:
                tcmd = split_cmd_as_list(raw_cmd, False)

            exp = expected_results[idx]
            try:
                if mgr.use_cluster_client and tcmd and str(tcmd[0]).lower() == "cluster":
                    ret = client.execute_command(*tcmd, target_nodes=client.get_default_node())
                else:
                    ret = client.execute_command(*tcmd)
            except Exception as cmd_exc:
                if is_error_matcher(exp):
                    ok, err_reason = match_error(exp, cmd_exc)
                    if ok:
                        continue
                    elapsed = (time.perf_counter() - t0) * 1000.0
                    print("failed", file=out)
                    return CaseExecution(
                        name=name,
                        category=category,
                        since=since,
                        spec=test_spec,
                        valkey_since=valkey_since,
                        tags=tags if isinstance(tags, str) else None,
                        protocol=protocol,
                        status="failed",
                        duration_ms=round(elapsed, 2),
                        reason=err_reason,
                        failed_command=raw_cmd,
                        commands=commands,
                    )
                raise

            if is_error_matcher(exp):
                elapsed = (time.perf_counter() - t0) * 1000.0
                print("failed", file=out)
                return CaseExecution(
                    name=name,
                    category=category,
                    since=since,
                    spec=test_spec,
                    valkey_since=valkey_since,
                    tags=tags if isinstance(tags, str) else None,
                    protocol=protocol,
                    status="failed",
                    duration_ms=round(elapsed, 2),
                    reason=f"expected error {exp['$error']!r}, but succeeded with: {ret!r}",
                    failed_command=raw_cmd,
                    commands=commands,
                )

            ok, reason = match_result(
                exp,
                ret,
                sort_result=use_sort,
                float_result=use_float,
                tolerance=tolerance,
            )
            if not ok:
                elapsed = (time.perf_counter() - t0) * 1000.0
                print("failed", file=out)
                return CaseExecution(
                    name=name,
                    category=category,
                    since=since,
                    spec=test_spec,
                    valkey_since=valkey_since,
                    tags=tags if isinstance(tags, str) else None,
                    protocol=protocol,
                    status="failed",
                    duration_ms=round(elapsed, 2),
                    reason=reason,
                    failed_command=raw_cmd,
                    commands=commands,
                )

        elapsed = (time.perf_counter() - t0) * 1000.0
        print("passed", file=out)
        return CaseExecution(
            name=name,
            category=category,
            since=since,
            spec=test_spec,
            valkey_since=valkey_since,
            tags=tags if isinstance(tags, str) else None,
            protocol=protocol,
            status="passed",
            duration_ms=round(elapsed, 2),
            commands=commands,
        )
    except Exception as exc:
        elapsed = (time.perf_counter() - t0) * 1000.0
        print("failed", file=out)
        reset_needed = True
        return CaseExecution(
            name=name,
            category=category,
            since=since,
            spec=test_spec,
            valkey_since=valkey_since,
            tags=tags if isinstance(tags, str) else None,
            protocol=protocol,
            status="failed",
            duration_ms=round(elapsed, 2),
            reason=f"{type(exc).__name__}: {exc}",
            failed_command=raw_cmd if "raw_cmd" in locals() else None,
            commands=commands,
        )
    finally:
        if reset_needed:
            try:
                mgr.reset_connection(protocol=protocol)
            except Exception:
                pass


def run_suite(
    mgr: RespClientManager,
    tests: List[Dict[str, Any]],
    *,
    product: str = "Redis",
    display_name: Optional[str] = None,
    provider: str = "opensource",
    configured_version: str = "latest",
    spec: str = "all",
    specific_version: Optional[str] = None,
    logfile: Optional[TextIO] = None,
    redis_versions: Optional[List[str]] = None,
    valkey_versions: Optional[List[str]] = None,
) -> SuiteRunReport:
    """Execute the full test suite in a single pass against a connected server."""
    t0 = time.perf_counter()
    server_info = mgr.probe_server_info()
    cases: List[CaseExecution] = []
    need_flush_all = False
    consecutive_conn_errs = 0

    for test in tests:
        case_res = execute_single_test(
            mgr,
            test,
            cluster=mgr.cluster,
            spec=spec,
            specific_version=specific_version,
            provider=provider,
            logfile=logfile,
            flush_all=need_flush_all,
        )
        cases.append(case_res)
        if case_res.status != "skipped":
            need_flush_all = _needs_flush_all_after(test.get("command", []))
            if (
                case_res.status == "failed"
                and case_res.protocol == 2
                and case_res.reason
                and ("ConnectionError" in case_res.reason or "connect error" in case_res.reason)
            ):
                consecutive_conn_errs += 1
                if consecutive_conn_errs >= 5:
                    print(
                        f"[runner] Server unreachable for {consecutive_conn_errs} consecutive cases — aborting early.",
                        file=logfile or sys.stdout,
                    )
                    break
            else:
                consecutive_conn_errs = 0

    duration_sec = time.perf_counter() - t0
    summary = compute_summaries(
        cases,
        cluster=mgr.cluster,
        redis_versions=redis_versions,
        valkey_versions=valkey_versions,
    )

    return SuiteRunReport(
        product=product,
        display_name=display_name or product,
        provider=provider,
        mode="cluster" if mgr.cluster else "standalone",
        configured_version=str(configured_version),
        detected_version=server_info.get("detected_version"),
        server_info=server_info,
        timestamp_utc=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        duration_sec=duration_sec,
        cases=cases,
        summary=summary,
    )


def print_cli_summary(
    report: SuiteRunReport,
    *,
    spec: str = "redis",
    specific_version: Optional[str] = None,
    show_failed: bool = False,
    logfile: Optional[TextIO] = None,
) -> int:
    """Print human-readable summary compatible with legacy CLI & CI output.

    Returns the number of failed tests in the requested scope.
    """
    out = logfile or sys.stdout
    print("-------- The result of tests --------", file=out)
    executed = [c for c in report.cases if c.status != "skipped"]

    if specific_version:
        total = len(executed)
        passed = sum(1 for c in executed if c.status == "passed")
        failed_cases = [c for c in executed if c.status == "failed"]
        rate = (passed / total * 100.0) if total else 0.0
        print(
            f"Summary: spec: {spec}, version: {specific_version}, total tests: {total}, "
            f"passed: {passed}, rate: {rate:.2f}%",
            file=out,
        )
        if show_failed and failed_cases:
            print(f"This is failed tests for {specific_version}:", file=out)
            for fc in failed_cases:
                cmd_info = f" [cmd: {fc.failed_command}]" if fc.failed_command else ""
                print(f"FailedTest(name={fc.name!r}, reason={fc.reason!r}{cmd_info})", file=out)
        return len(failed_cases)

    # Group by `since` version using semantic version sorting
    by_ver: Dict[str, List[CaseExecution]] = {}
    for c in executed:
        ver_key = get_test_since(
            {"since": c.since, "spec": c.spec, "valkey_since": c.valkey_since},
            spec="redis" if spec == "all" else spec,
        ) or c.since
        by_ver.setdefault(ver_key, []).append(c)

    total_failed = 0
    for ver in sorted(by_ver.keys(), key=parse_version):
        items = by_ver[ver]
        passed = sum(1 for c in items if c.status == "passed")
        total = len(items)
        rate = (passed / total * 100.0) if total else 0.0
        print(
            f"Summary: version: {ver}, total tests: {total}, passed: {passed}, rate: {rate:.2f}%",
            file=out,
        )

    if show_failed:
        for ver in sorted(by_ver.keys(), key=parse_version):
            failed_cases = [c for c in by_ver[ver] if c.status == "failed"]
            if failed_cases:
                total_failed += len(failed_cases)
                print(f"This is failed tests for {ver}:", file=out)
                for fc in failed_cases:
                    cmd_info = f" [cmd: {fc.failed_command}]" if fc.failed_command else ""
                    print(f"FailedTest(name={fc.name!r}, reason={fc.reason!r}{cmd_info})", file=out)
    else:
        total_failed = sum(1 for c in executed if c.status == "failed")

    return total_failed
