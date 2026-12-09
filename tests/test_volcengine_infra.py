"""Unit tests for dynamic Volcengine Redis discovery, VPC reuse & zero-leak cleanup."""

from __future__ import annotations

import datetime
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import volcengine_infra  # noqa: E402


def test_select_cheapest_redis_specs_respects_node_1_constraint():
    specs = [
        # Standard Standalone (node=1, min valid cap=1024 -> total 1024)
        {
            "ArchType": "Standard",
            "InstanceClass": "Standalone",
            "NodeNumbers": [1],
            "ShardNumbers": [1],
            "ShardCapacitySpecs": [{"ShardCapacity": 256}, {"ShardCapacity": 1024}, {"ShardCapacity": 2048}],
        },
        # Standard PrimarySecondary (node=2, cap=256 -> total 512 < 1024 => cheaper!)
        {
            "ArchType": "Standard",
            "InstanceClass": "PrimarySecondary",
            "NodeNumbers": [2, 3],
            "ShardNumbers": [1],
            "ShardCapacitySpecs": [{"ShardCapacity": 256}, {"ShardCapacity": 1024}],
        },
        # Cluster Standalone (2 shards * 1 node * 1024 = 2048)
        {
            "ArchType": "Cluster",
            "InstanceClass": "Standalone",
            "NodeNumbers": [1],
            "ShardNumbers": [2, 4, 8],
            "ShardCapacitySpecs": [{"ShardCapacity": 1024}, {"ShardCapacity": 2048}],
        },
        # Cluster PrimarySecondary (2 shards * 2 nodes * 1024 = 4096)
        {
            "ArchType": "Cluster",
            "InstanceClass": "PrimarySecondary",
            "NodeNumbers": [2],
            "ShardNumbers": [2, 4],
            "ShardCapacitySpecs": [{"ShardCapacity": 1024}],
        },
    ]
    res = volcengine_infra.select_cheapest_redis_specs(specs)
    assert res["std_node_number"] == 1
    assert res["std_shard_capacity"] == 1024
    assert res["cls_enabled"] is True
    assert res["cls_shard_number"] == 2
    assert res["cls_node_number"] == 1
    assert res["cls_shard_capacity"] == 1024


def test_resolve_highest_redis_version():
    def fake_caller(ak, sk, service, region, action, params=None):
        assert action == "DescribeParameterGroups"
        return {
            "ParameterGroups": [
                {"EngineVersion": "5.0"},
                {"EngineVersion": "7.0"},
                {"EngineVersion": "6.0"},
            ]
        }

    assert volcengine_infra.resolve_highest_redis_version("ak", "sk", "cn-beijing", caller=fake_caller) == "7.0"


def test_sign_volc_v4_headers_format():
    q, headers = volcengine_infra.sign_volc_v4_headers(
        ak="ak123",
        sk="sk456",
        signing_service="Redis",
        region="cn-beijing",
        host="redis.cn-beijing.volcengineapi.com",
        method="POST",
        query_params={"Action": "DescribeDBInstanceSpecs", "Version": "2020-12-07"},
        body_bytes=b"{}",
        content_type="application/json; charset=utf-8",
        now=datetime.datetime(2026, 12, 9, 0, 0, 0, tzinfo=datetime.timezone.utc),
    )
    assert "Action=DescribeDBInstanceSpecs&Version=2020-12-07" == q
    assert headers["Authorization"].startswith("HMAC-SHA256 Credential=ak123/20261209/cn-beijing/Redis/request,")
    assert headers["X-Date"] == "20261209T000000Z"


def test_cleanup_orphans_sweeps_leaked_and_protects_user():
    now = datetime.datetime(2026, 12, 9, 12, 0, 0, tzinfo=datetime.timezone.utc)
    deleted: List[Tuple[str, Any]] = []

    def fake_caller(ak, sk, service, region, action, params=None):
        params = params or {}
        if service == "redis" and action == "DescribeDBInstances":
            return {
                "Instances": [
                    {
                        "InstanceId": "redis-cur",
                        "InstanceName": "resp-volc-std-aaa",
                        "ChargeType": "PostPaid",
                        "Status": "Running",
                        "CreateTime": "2026-12-09T11:58:00Z",
                        "Tags": [{"Key": "run_id", "Value": "run-777"}],
                    },
                    {
                        "InstanceId": "redis-user",
                        "InstanceName": "prod-volc-redis",
                        "ChargeType": "PostPaid",
                        "Status": "Running",
                        "CreateTime": "2025-01-01T00:00:00Z",
                    },
                ]
            }
        if service == "redis" and action == "DeleteDBInstance":
            deleted.append(("redis", params["InstanceId"]))
            return {}
        if service == "ecs" and action == "DescribeInstances":
            return {"Instances": []}
        if service == "vpc" and action == "DescribeEipAddresses":
            return {"EipAddresses": []}
        if service == "ecs" and action == "DescribeKeyPairs":
            return {"KeyPairs": []}
        if service == "vpc" and action == "DescribeSecurityGroups":
            return {"SecurityGroups": []}
        if service == "redis" and action == "DescribeAllowLists":
            return {"AllowLists": []}
        raise AssertionError(f"Unexpected call {service}.{action}")

    counts = volcengine_infra.cleanup_orphans(
        "ak", "sk", "cn-beijing", run_id="run-777", caller=fake_caller, now=now
    )
    assert counts["redis"] == 1
    assert ("redis", "redis-cur") in deleted
    assert ("redis", "redis-user") not in deleted
