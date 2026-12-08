"""Schema validation and dashboard report generation tests."""

import json
import os

from resp_compat.report import generate_dashboard, load_result_files
from resp_compat.runner import CaseExecution, SuiteRunReport, compute_summaries
from resp_compat.schema import validate_cts


def test_cts_json_schema_is_valid():
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(repo_root, "cts.json"), "r", encoding="utf-8") as f:
        tests = json.load(f)
    errors = validate_cts(tests)
    assert errors == [], f"cts.json validation failed: {errors}"
    assert len(tests) >= 1500


def test_dashboard_generation(tmp_path):
    cases = [
        CaseExecution("del command", "generic", "1.0.0", "both", None, None, 2, "passed", 1.2, commands=["del k"]),
        CaseExecution("hexpire", "hash", "7.4.0", "both", "9.0.0", None, 2, "passed", 1.5, commands=["hexpire h 60 fields 1 f"]),
        CaseExecution("digest", "string", "8.4.0", "redis", None, None, 2, "failed", 2.0, reason="unknown command", failed_command="digest k", commands=["digest k"]),
    ]
    summary = compute_summaries(cases, cluster=False)
    rep = SuiteRunReport(
        product="Valkey",
        display_name="Valkey",
        provider="opensource",
        mode="standalone",
        configured_version="latest",
        detected_version="9.2.1",
        server_info={"valkey_version": "9.2.1"},
        timestamp_utc="2026-12-08T00:00:00Z",
        duration_sec=1.23,
        cases=cases,
        summary=summary,
    )
    res_dir = tmp_path / "results"
    res_dir.mkdir()
    (res_dir / "Valkey.json").write_text(json.dumps(rep.to_dict()), encoding="utf-8")
    redis_rep = dict(rep.to_dict(), product="Redis", display_name="Redis")
    (res_dir / "Redis.json").write_text(json.dumps(redis_rep), encoding="utf-8")

    loaded = load_result_files(str(res_dir))
    assert len(loaded) == 2
    assert loaded[0]["product"] == "Valkey"
    assert loaded[1]["product"] == "Redis"
    assert loaded[0]["summary"]["redis"]["7.4.0"]["rate"] == 100.0
    assert loaded[0]["summary"]["redis"]["8.4.0"]["rate"] < 100.0
    assert loaded[0]["summary"]["valkey"]["9.0.0"]["rate"] == 100.0

    site_dir = tmp_path / "site"
    idx = generate_dashboard(loaded, str(site_dir))
    assert os.path.exists(idx)
    html_text = open(idx, encoding="utf-8").read()
    assert 'data-theme="light"' in html_text
    assert '<div class="panel active" id="panel-valkey"></div>' in html_text
    assert os.path.exists(site_dir / "data.json")
    assert os.path.exists(site_dir / "history.json")
    assert os.path.exists(site_dir / "details" / "Valkey.html")
    assert os.path.exists(site_dir / "badges" / "Valkey.json")
