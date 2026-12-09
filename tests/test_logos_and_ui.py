"""Unit tests for OSS & Cloud inline SVG logos and redesigned HTML dashboard."""

from __future__ import annotations

import json
from pathlib import Path

from resp_compat.logos import (
    ALL_LOGOS,
    CLOUD_LOGOS,
    IMAGE_LOGOS,
    OSS_LOGOS,
    PROVIDER_META,
    render_logo_svg,
    resolve_product_logo_key,
)
from resp_compat.report import generate_dashboard, load_result_files


def test_all_oss_and_cloud_logos_exist_and_render():
    expected_oss = {"valkey", "redis", "dragonfly", "garnet", "keydb", "kvrocks", "pika", "redict"}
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
    assert resolve_product_logo_key("KeyDB", "opensource") == "keydb"
    assert resolve_product_logo_key("Kvrocks", "opensource") == "kvrocks"
    assert resolve_product_logo_key("Pika", "opensource") == "pika"
    assert resolve_product_logo_key("Redict", "opensource") == "redict"
    assert resolve_product_logo_key("AliyunTair", "aliyun") == "aliyun"
    assert resolve_product_logo_key("TencentRedis", "tencent") == "tencent"
    assert resolve_product_logo_key("VolcengineRedis", "volcengine") == "volcengine"
    assert resolve_product_logo_key("AWSElastiCacheValkey", "aws") == "aws"
    assert resolve_product_logo_key("AzureRedis", "azure") == "azure"
    assert resolve_product_logo_key("GoogleMemorystore", "gcp") == "gcp"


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
