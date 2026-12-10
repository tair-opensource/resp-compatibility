"""Unit tests for OSS & Cloud inline SVG logos and redesigned HTML dashboard."""

from __future__ import annotations

import json
from pathlib import Path

from resp_compat.logos import (
    ALL_LOGOS,
    CLOUD_LOGOS,
    CLOUD_PRODUCT_URLS,
    IMAGE_LOGOS,
    OSS_LOGOS,
    OSS_REPO_URLS,
    PROVIDER_META,
    render_logo_svg,
    resolve_product_logo_key,
    resolve_product_url,
)
from resp_compat.report import (
    DEFAULT_SPEC,
    DEFAULT_THEME,
    PROVIDER_ORDER,
    REPORT_SCHEMA_VERSION,
    SPEC_BASELINE_PRODUCTS,
    filter_reports_for_spec,
    generate_dashboard,
    load_result_files,
    sort_reports,
)


def test_all_oss_and_cloud_logos_exist_and_render():
    expected_oss = {"valkey", "redis", "dragonfly", "garnet", "kvrocks", "pikiwidb"}
    expected_cloud = {"aliyun", "aws", "azure", "gcp", "tencent", "volcengine", "huawei", "opensource"}
    assert expected_oss.issubset(set(OSS_LOGOS.keys()))
    assert expected_cloud.issubset(set(CLOUD_LOGOS.keys()))
    assert IMAGE_LOGOS["valkey"] == "https://avatars.githubusercontent.com/u/164458127?s=60&v=4"
    assert IMAGE_LOGOS["garnet"] == "https://avatars.githubusercontent.com/u/6154722?s=60&v=4"
    for key in expected_oss | expected_cloud:
        rendered = render_logo_svg(key, size=24)
        if key in IMAGE_LOGOS:
            assert rendered.startswith("<img ")
            assert IMAGE_LOGOS[key] in rendered
        else:
            assert rendered.startswith("<svg ")
            assert 'viewBox="0 0 24 24"' in rendered
            assert rendered.endswith("</svg>")
    for prov in expected_cloud:
        assert prov in PROVIDER_META


def test_resolve_product_logo_key_all_targets():
    assert resolve_product_logo_key("Valkey", "opensource") == "valkey"
    assert resolve_product_logo_key("ValkeyCluster", "opensource") == "valkey"
    assert resolve_product_logo_key("Redis", "opensource") == "redis"
    assert resolve_product_logo_key("Dragonfly", "opensource") == "dragonfly"
    assert resolve_product_logo_key("Garnet", "opensource") == "garnet"
    assert resolve_product_logo_key("Kvrocks", "opensource") == "kvrocks"
    assert resolve_product_logo_key("PikiwiDB", "opensource") == "pikiwidb"
    assert resolve_product_logo_key("AliyunTair", "aliyun") == "aliyun"
    assert resolve_product_logo_key("TencentRedis", "tencent") == "tencent"
    assert resolve_product_logo_key("VolcengineRedis", "volcengine") == "volcengine"
    assert resolve_product_logo_key("AWSElastiCacheValkey", "aws") == "aws"
    assert resolve_product_logo_key("AzureRedis", "azure") == "azure"
    assert resolve_product_logo_key("GoogleMemorystore", "gcp") == "gcp"


def test_resolve_product_url_all_oss_and_clouds():
    assert resolve_product_url("Valkey", "opensource") == "https://github.com/valkey-io/valkey"
    assert resolve_product_url("ValkeyCluster", "opensource") == "https://github.com/valkey-io/valkey"
    assert resolve_product_url("Redis", "opensource") == "https://github.com/redis/redis"
    assert resolve_product_url("Dragonfly", "opensource") == "https://github.com/dragonflydb/dragonfly"
    assert resolve_product_url("Garnet", "opensource") == "https://github.com/microsoft/garnet"
    assert resolve_product_url("Kvrocks", "opensource") == "https://github.com/apache/kvrocks"
    assert resolve_product_url("PikiwiDB", "opensource") == "https://github.com/OpenAtomFoundation/pikiwidb"
    assert resolve_product_url("AliyunTair", "aliyun") == CLOUD_PRODUCT_URLS["aliyun"]
    assert resolve_product_url("AliyunValkey", "aliyun") == CLOUD_PRODUCT_URLS["aliyun"]
    assert resolve_product_url("TencentValkey", "tencent") == CLOUD_PRODUCT_URLS["tencent"]
    assert resolve_product_url("VolcengineRedis", "volcengine") == CLOUD_PRODUCT_URLS["volcengine"]
    assert resolve_product_url("AWSElastiCacheValkey", "aws") == CLOUD_PRODUCT_URLS["aws"]
    assert resolve_product_url("AzureRedis", "azure") == CLOUD_PRODUCT_URLS["azure"]
    assert resolve_product_url("GoogleMemorystore", "gcp") == CLOUD_PRODUCT_URLS["gcp"]
    assert set(OSS_REPO_URLS.keys()) == {"valkey", "redis", "dragonfly", "garnet", "kvrocks", "pikiwidb"}


def test_dashboard_includes_logos_tencent_and_volcengine(tmp_path: Path):
    def make_rep(product, display, provider, mode="standalone"):
        return {
            "product": product,
            "display_name": display,
            "provider": provider,
            "mode": mode,
            "configured_version": "7.0",
            "detected_version": "7.0.15",
            "timestamp_utc": "2026-12-09T00:00:00Z",
            "duration_sec": 1.2,
            "summary": {
                "overall": {"passed": 10, "failed": 0, "total": 10, "rate": 100.0},
                "redis": {"7.0.0": {"passed": 10, "failed": 0, "total": 10, "rate": 100.0}},
                "valkey": {"9.2.0": {"passed": 10, "failed": 0, "total": 10, "rate": 100.0}},
                "categories": {"string": {"passed": 10, "failed": 0, "total": 10, "rate": 100.0}},
            },
            "cases": [
                {
                    "name": "set command",
                    "category": "string",
                    "since": "1.0.0",
                    "spec": "both",
                    "protocol": 2,
                    "status": "passed",
                    "duration_ms": 0.5,
                    "commands": ["set k v"],
                }
            ],
        }

    res_dir = tmp_path / "results"
    res_dir.mkdir()
    for rep in [
        make_rep("Valkey", "Valkey", "opensource"),
        make_rep("Redis", "Redis", "opensource"),
        make_rep("TencentRedis", "TencentDB for Redis", "tencent"),
        make_rep("VolcengineRedis", "Volcengine Cache for Redis", "volcengine"),
        make_rep("VolcengineRedisCluster", "Volcengine Cache for Redis Cluster", "volcengine", "cluster"),
    ]:
        (res_dir / f"{rep['product']}.json").write_text(json.dumps(rep), encoding="utf-8")

    loaded = load_result_files(str(res_dir))
    assert loaded[0]["product"] == "Valkey"
    assert [r["product"] for r in loaded if r["mode"] == "standalone"] == [
        "Valkey",
        "Redis",
        "TencentRedis",
        "VolcengineRedis",
    ]

    site_dir = tmp_path / "site"
    idx = generate_dashboard(loaded, str(site_dir))
    html = Path(idx).read_text(encoding="utf-8")
    assert 'data-theme="light"' in html
    assert 'id="panel-valkey"' in html
    assert 'id="resp-logos"' in html
    assert '"volcengine":' in html
    assert '"tencent":' in html
    assert '"valkey":' in html
    detail_volc = (site_dir / "details" / "VolcengineRedis.html").read_text(encoding="utf-8")
    assert "Volcengine Cache for Redis" in detail_volc
    assert "<svg " in detail_volc
    assert f'href="{CLOUD_PRODUCT_URLS["volcengine"]}"' in detail_volc
    detail_valkey = (site_dir / "details" / "Valkey.html").read_text(encoding="utf-8")
    assert f'href="{OSS_REPO_URLS["valkey"]}"' in detail_valkey
    data_json = json.loads((site_dir / "data.json").read_text(encoding="utf-8"))
    urls_by_prod = {r["product"]: r["product_url"] for r in data_json["reports"]}
    assert urls_by_prod["Valkey"] == "https://github.com/valkey-io/valkey"
    assert urls_by_prod["VolcengineRedis"] == CLOUD_PRODUCT_URLS["volcengine"]
    assert '<a class="prov-chip"' in html


def test_report_layout_spec_baselines_and_determinism(tmp_path: Path):
    """Lock down canonical report layout, top-right actions, spec-aware baseline & deterministic output."""
    def make_rep(product, display, provider, mode="standalone"):
        return {
            "product": product,
            "display_name": display,
            "provider": provider,
            "mode": mode,
            "configured_version": "latest",
            "detected_version": "9.2.2",
            "timestamp_utc": "2026-12-09T00:00:00Z",
            "duration_sec": 1.0,
            "summary": {
                "overall": {"passed": 10, "failed": 0, "total": 10, "rate": 100.0},
                "redis": {"8.12.0": {"passed": 10, "failed": 0, "total": 10, "rate": 100.0}},
                "valkey": {"9.2.0": {"passed": 10, "failed": 0, "total": 10, "rate": 100.0}},
                "categories": {"string": {"passed": 10, "failed": 0, "total": 10, "rate": 100.0}},
            },
            "cases": [],
        }

    reps = [
        make_rep("VolcengineRedis", "Volcengine Cache for Redis", "volcengine"),
        make_rep("RedisCluster", "Redis Cluster", "opensource", "cluster"),
        make_rep("ValkeyCluster", "Valkey Cluster", "opensource", "cluster"),
        make_rep("Redis", "Redis", "opensource"),
        make_rep("Valkey", "Valkey", "opensource"),
        make_rep("Dragonfly", "Dragonfly", "opensource"),
        make_rep("AliyunValkey", "Alibaba Cloud Valkey", "aliyun"),
    ]

    # 1. Spec-aware canonical sorting (Valkey first in Valkey spec, Redis first in Redis spec)
    valkey_sorted = sort_reports(reps, spec="valkey")
    assert [r["product"] for r in valkey_sorted if r["mode"] == "standalone"] == [
        "Valkey", "Redis", "Dragonfly", "AliyunValkey", "VolcengineRedis",
    ]
    assert [r["product"] for r in valkey_sorted if r["mode"] == "cluster"] == [
        "ValkeyCluster", "RedisCluster",
    ]

    redis_sorted = sort_reports(reps, spec="redis")
    assert [r["product"] for r in redis_sorted if r["mode"] == "standalone"] == [
        "Redis", "Valkey", "Dragonfly", "AliyunValkey", "VolcengineRedis",
    ]
    assert [r["product"] for r in redis_sorted if r["mode"] == "cluster"] == [
        "RedisCluster", "ValkeyCluster",
    ]

    # 2. Deterministic output regardless of caller input order
    site_a = tmp_path / "site_a"
    site_b = tmp_path / "site_b"
    generate_dashboard(reps, str(site_a))
    generate_dashboard(list(reversed(reps)), str(site_b))

    data_a = json.loads((site_a / "data.json").read_text(encoding="utf-8"))
    data_b = json.loads((site_b / "data.json").read_text(encoding="utf-8"))
    assert data_a["schema_version"] == REPORT_SCHEMA_VERSION
    assert data_a["default_theme"] == DEFAULT_THEME == "light"
    assert data_a["default_spec"] == DEFAULT_SPEC == "valkey"
    assert data_a["provider_order"] == list(PROVIDER_ORDER)
    assert data_a["spec_baselines"] == {
        "valkey": list(SPEC_BASELINE_PRODUCTS["valkey"]),
        "redis": list(SPEC_BASELINE_PRODUCTS["redis"]),
    }
    assert [r["product"] for r in data_a["reports"]] == [r["product"] for r in data_b["reports"]]

    # 3. Top-right action bar structure & dynamic baseline helpers in HTML
    html = (site_a / "index.html").read_text(encoding="utf-8")
    hero_top_start = html.index('<div class="hero-top">')
    logo_strip_pos = html.index('<div class="logo-strip" id="logoStrip"></div>')
    hero_top_block = html[hero_top_start:logo_strip_pos]
    assert '<div class="hero-actions">' in hero_top_block
    assert 'id="themeBtn"' in hero_top_block
    assert 'href="data.json"' in hero_top_block
    assert 'https://github.com/tair-opensource/resp-compatibility' in hero_top_block
    # Actions must stay inside .hero-top and NOT be pushed down by #logoStrip
    assert hero_top_block.index('class="hero-copy"') < hero_top_block.index('class="hero-actions"')
    # JS spec-aware baseline, filtering & sorting must be present
    assert "function isBaselineForSpec(r, spec)" in html
    assert "function filterForSpec(items, spec)" in html
    assert "function sortForSpec(items, spec)" in html
    assert "row-baseline-redis" in html
    assert "renderKPIs(activeSpec)" in html


def test_valkey_spec_hides_cloud_redis_when_same_provider_has_valkey():
    """Option A: in Valkey Spec, hide cloud Redis siblings when that cloud/mode already has Valkey."""
    reps = [
        {"product": "Valkey", "provider": "opensource", "mode": "standalone"},
        {"product": "Redis", "provider": "opensource", "mode": "standalone"},
        {"product": "AliyunValkey", "provider": "aliyun", "mode": "standalone"},
        {"product": "AliyunTair", "provider": "aliyun", "mode": "standalone"},
        {"product": "AliyunRedis", "provider": "aliyun", "mode": "standalone"},
        {"product": "AliyunValkeyCluster", "provider": "aliyun", "mode": "cluster"},
        {"product": "AliyunTairCluster", "provider": "aliyun", "mode": "cluster"},
        {"product": "AliyunRedisCluster", "provider": "aliyun", "mode": "cluster"},
        {"product": "TencentValkey", "provider": "tencent", "mode": "standalone"},
        {"product": "TencentRedis", "provider": "tencent", "mode": "standalone"},
        {"product": "TencentValkeyCluster", "provider": "tencent", "mode": "cluster"},
        {"product": "TencentRedisCluster", "provider": "tencent", "mode": "cluster"},
        {"product": "VolcengineRedis", "provider": "volcengine", "mode": "standalone"},
        {"product": "VolcengineRedisCluster", "provider": "volcengine", "mode": "cluster"},
    ]

    valkey_prods = [r["product"] for r in filter_reports_for_spec(reps, "valkey")]
    assert "Redis" in valkey_prods
    assert "AliyunValkey" in valkey_prods and "AliyunTair" in valkey_prods
    assert "AliyunRedis" not in valkey_prods and "AliyunRedisCluster" not in valkey_prods
    assert "TencentValkey" in valkey_prods and "TencentValkeyCluster" in valkey_prods
    assert "TencentRedis" not in valkey_prods and "TencentRedisCluster" not in valkey_prods
    assert "VolcengineRedis" in valkey_prods and "VolcengineRedisCluster" in valkey_prods

    redis_prods = [r["product"] for r in filter_reports_for_spec(reps, "redis")]
    assert len(redis_prods) == len(reps)
    assert "AliyunRedis" in redis_prods and "TencentRedis" in redis_prods


def test_load_result_files_preserves_missing_provider_from_fallback(tmp_path: Path):
    """When a cloud provider transiently fails, fallback_data_json preserves its last valid reports."""
    def make_rep(product, display, provider, version, ts, mode="standalone"):
        return {
            "product": product,
            "display_name": display,
            "provider": provider,
            "mode": mode,
            "configured_version": version,
            "detected_version": version,
            "timestamp_utc": ts,
            "duration_sec": 1.0,
            "summary": {
                "overall": {"passed": 1, "failed": 1, "total": 2, "rate": 50.0},
                "redis": {"7.0.0": {"passed": 1, "failed": 1, "total": 2, "rate": 50.0}},
                "valkey": {"9.2.0": {"passed": 1, "failed": 1, "total": 2, "rate": 50.0}},
                "categories": {"string": {"passed": 1, "failed": 1, "total": 2, "rate": 50.0}},
            },
            "cases": [
                {
                    "name": "set command",
                    "category": "string",
                    "since": "1.0.0",
                    "spec": "both",
                    "protocol": 2,
                    "status": "passed",
                    "duration_ms": 0.4,
                    "commands": ["set k v"],
                },
                {
                    "name": "failing cmd",
                    "category": "string",
                    "since": "7.0.0",
                    "spec": "redis",
                    "protocol": 2,
                    "status": "failed",
                    "reason": "ERR unknown",
                    "failed_command": "FOO",
                    "duration_ms": 0.6,
                    "commands": ["FOO"],
                },
            ],
        }

    # Build a previous published site containing Valkey + Tencent + Volcengine
    prev_site = tmp_path / "prev_site"
    prev_reps = [
        make_rep("Valkey", "Valkey", "opensource", "9.2.1", "2026-12-08T00:00:00Z"),
        make_rep("TencentRedis", "TencentDB for Redis", "tencent", "7.0.1", "2026-12-08T00:00:00Z"),
        make_rep("TencentLegacy", "Old Tencent", "tencent", "6.2.0", "2026-12-08T00:00:00Z"),
        make_rep("VolcengineRedis", "Volcengine Cache for Redis", "volcengine", "7.0.15", "2026-12-08T00:00:00Z"),
    ]
    generate_dashboard(prev_reps, str(prev_site))

    # Fresh run has Valkey + TencentRedis (no Volcengine, and no TencentLegacy)
    fresh_dir = tmp_path / "fresh"
    fresh_dir.mkdir()
    for rep in [
        make_rep("Valkey", "Valkey", "opensource", "9.2.2", "2026-12-09T00:00:00Z"),
        make_rep("TencentRedis", "TencentDB for Redis", "tencent", "7.0.2", "2026-12-09T00:00:00Z"),
    ]:
        (fresh_dir / f"{rep['product']}.json").write_text(json.dumps(rep), encoding="utf-8")

    loaded = load_result_files(str(fresh_dir), fallback_data_json=str(prev_site / "data.json"))
    by_prod = {r["product"]: r for r in loaded}
    # Fresh providers use fresh data and do not resurrect removed products
    assert by_prod["Valkey"]["detected_version"] == "9.2.2"
    assert by_prod["TencentRedis"]["detected_version"] == "7.0.2"
    assert "TencentLegacy" not in by_prod
    # Missing provider (volcengine) is preserved with expanded case keys
    assert "VolcengineRedis" in by_prod
    volc = by_prod["VolcengineRedis"]
    assert volc["timestamp_utc"] == "2026-12-08T00:00:00Z"
    assert [c["name"] for c in volc["cases"]] == ["set command", "failing cmd"]
    assert volc["cases"][1]["failed_command"] == "FOO"

    # Regenerating dashboard with restored fallback succeeds and writes detail page
    new_site = tmp_path / "new_site"
    generate_dashboard(loaded, str(new_site))
    detail_html = (new_site / "details" / "VolcengineRedis.html").read_text(encoding="utf-8")
    assert "Volcengine Cache for Redis" in detail_html
    assert "ERR unknown" in detail_html


def test_compare_your_db_temp_overlay_ui_and_assets(tmp_path: Path):
    """Verify Option-A Compare Your DB modal, temporary overlay engine, custom logo & Dockerfile."""
    assert "custom" in ALL_LOGOS
    assert "custom" in PROVIDER_META
    assert render_logo_svg("custom", size=22).startswith("<svg ")

    rep = {
        "product": "Valkey",
        "display_name": "Valkey",
        "provider": "opensource",
        "mode": "standalone",
        "configured_version": "latest",
        "detected_version": "9.2.2",
        "timestamp_utc": "2026-12-10T00:00:00Z",
        "duration_sec": 1.0,
        "summary": {
            "overall": {"passed": 10, "failed": 0, "total": 10, "rate": 100.0},
            "redis": {"8.12.0": {"passed": 10, "failed": 0, "total": 10, "rate": 100.0}},
            "valkey": {"9.2.0": {"passed": 10, "failed": 0, "total": 10, "rate": 100.0}},
            "categories": {"string": {"passed": 10, "failed": 0, "total": 10, "rate": 100.0}},
        },
        "cases": [],
    }
    site_dir = tmp_path / "site"
    idx = generate_dashboard([rep], str(site_dir))
    html = Path(idx).read_text(encoding="utf-8")

    # Hero CTA + temporary banner + studio modal + temp seed script
    assert 'id="compareBtn"' in html
    assert 'id="tempBanner"' in html
    assert 'id="compareModalBg"' in html
    assert 'id="resp-temp-seed"' in html
    assert 'ghcr.io/tair-opensource/resp-compatibility' in html

    # Client-side temporary overlay, sharing, export & password hygiene hooks
    for sym in (
        "const BASE_REPORTS = DATA.reports || [];",
        "function allReports()",
        "function normalizeImportedReport(",
        "window.openTempDetailPage = function(",
        "window.copyTempShareLink = async function()",
        "window.exportTempHtml = function()",
        "hydrateTemporaryReports();",
    ):
        assert sym in html

    # Official data.json remains completely clean (no temporary entries)
    data_json = json.loads((site_dir / "data.json").read_text(encoding="utf-8"))
    assert [r["product"] for r in data_json["reports"]] == ["Valkey"]

    # Dockerfile exists at repo root with expected entrypoint
    repo_root = Path(__file__).resolve().parent.parent
    dockerfile = (repo_root / "Dockerfile").read_text(encoding="utf-8")
    assert 'ENTRYPOINT ["python3", "/app/resp_compatibility.py"]' in dockerfile

