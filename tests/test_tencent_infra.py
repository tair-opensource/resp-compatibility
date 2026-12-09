"""Unit tests for dynamic Tencent Cloud Redis/Valkey discovery, VPC reuse & cleanup."""

from __future__ import annotations

import datetime
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import tencent_infra  # noqa: E402


def _sample_product_info() -> Dict[str, Any]:
    return {
        "RegionSet": [
            {
                "RegionId": "ap-hongkong",
                "ZoneSet": [
                    {
                        "ZoneId": "ap-hongkong-2",
                        "ProductSet": [
                            # Only Redis 7.0 + Valkey 8.0 in hongkong
                            {
                                "PayMode": "0",
                                "Saleout": False,
                                "Type": 15,
                                "TypeName": "Redis 7.0内存版（标准架构）",
                                "Version": "Redis 7.0",
                                "ShardSize": ["1", "2", "4"],
                                "ShardNum": ["1"],
                                "ReplicaNum": ["1", "2"],
                            },
                            {
                                "PayMode": "0",
                                "Saleout": False,
                                "Type": 19,
                                "TypeName": "Valkey 8.0内存版（标准架构）",
                                "Version": "Valkey 8.0",
                                "ShardSize": ["1", "2"],
                                "ShardNum": ["1"],
                                "ReplicaNum": ["1"],
                            },
                        ],
                    }
                ],
            },
            {
                "RegionId": "ap-guangzhou",
                "ZoneSet": [
                    {
                        "ZoneId": "ap-guangzhou-6",
                        "ProductSet": [
                            # PrePaid should be ignored
                            {
                                "PayMode": "1",
                                "Saleout": False,
                                "Type": 21,
                                "Version": "Valkey 9.0",
                                "ShardSize": ["1"],
                                "ShardNum": ["1"],
                                "ReplicaNum": ["1"],
                            },
                            # Older Redis 6.2 should lose to 7.0
                            {
                                "PayMode": "0",
                                "Saleout": False,
                                "Type": 12,
                                "TypeName": "Redis 6.2内存版（标准架构）",
                                "Version": "Redis 6.2",
                                "ShardSize": ["1"],
                                "ShardNum": ["1"],
                                "ReplicaNum": ["1"],
                            },
                            # Highest Redis 7.0 Std (with 0.25 GB cheapest!)
                            {
                                "PayMode": "0",
                                "Saleout": False,
                                "Type": 15,
                                "TypeName": "Redis 7.0内存版（标准架构）",
                                "Version": "Redis 7.0",
                                "ShardSize": ["0.25", "1", "2"],
                                "ShardNum": ["1"],
                                "ReplicaNum": ["1", "2"],
                            },
                            # Highest Redis 7.0 Cluster
                            {
                                "PayMode": "0",
                                "Saleout": False,
                                "Type": 16,
                                "TypeName": "Redis 7.0内存版（集群架构）",
                                "Version": "Redis 7.0",
                                "ShardSize": ["1", "2"],
                                "ShardNum": ["3", "5"],
                                "ReplicaNum": ["1", "2"],
                            },
                            # Highest Valkey 9.0 Std
                            {
                                "PayMode": "0",
                                "Saleout": False,
                                "Type": 21,
                                "TypeName": "Valkey 9.0内存版（标准架构）",
                                "Version": "Valkey 9.0",
                                "ShardSize": ["1", "2"],
                                "ShardNum": ["1"],
                                "ReplicaNum": ["1", "2"],
                            },
                            # Highest Valkey 9.0 Cluster
                            {
                                "PayMode": "0",
                                "Saleout": False,
                                "Type": 22,
                                "TypeName": "Valkey 9.0内存版（集群架构）",
                                "Version": "Valkey 9.0",
                                "ShardSize": ["1", "2"],
                                "ShardNum": ["3", "5"],
                                "ReplicaNum": ["1", "2"],
                            },
                        ],
                    }
                ],
            },
        ]
    }


def test_select_best_zone_plan_picks_highest_redis_and_valkey_cheapest():
    plan = tencent_infra.select_best_zone_plan(_sample_product_info(), preferred_region="ap-hongkong")
    assert plan["region"] == "ap-guangzhou"
    assert plan["zone"] == "ap-guangzhou-6"
    assert plan["redis_version"] == "7.0"
    assert plan["redis_std_type_id"] == 15
    assert plan["redis_std_mem_size"] == 256
    assert plan["redis_cls_enabled"] is True
    assert plan["redis_cls_type_id"] == 16
    assert plan["redis_cls_shard_num"] == 3
    assert plan["valkey_enabled"] is True
    assert plan["valkey_version"] == "9.0"
    assert plan["valkey_std_type_id"] == 21
    assert plan["valkey_std_mem_size"] == 1024
    assert plan["valkey_cls_enabled"] is True
    assert plan["valkey_cls_type_id"] == 22


def test_select_best_zone_plan_respects_cvm_stock_filter():
    info = _sample_product_info()
    # Add ap-guangzhou-7 alongside ap-guangzhou-6, but mark ONLY ap-guangzhou-7 as having CVM stock
    gz7 = dict(info["RegionSet"][1]["ZoneSet"][0], ZoneId="ap-guangzhou-7")
    info["RegionSet"][1]["ZoneSet"].append(gz7)
    plan = tencent_infra.select_best_zone_plan(
        info,
        preferred_region="ap-guangzhou",
        cvm_zones_by_region={"ap-guangzhou": {"ap-guangzhou-7": "SA2.MEDIUM4"}},
    )
    assert plan["zone"] == "ap-guangzhou-7"
    assert plan["bastion_instance_type"] == "SA2.MEDIUM4"


def test_sign_tc3_headers_format():
    headers = tencent_infra.sign_tc3_headers(
        secret_id="sid",
        secret_key="skey",
        service="redis",
        host="redis.tencentcloudapi.com",
        action="DescribeProductInfo",
        version="2018-04-12",
        region="ap-guangzhou",
        payload="{}",
        timestamp=1700000000,
    )
    assert headers["Authorization"].startswith("TC3-HMAC-SHA256 Credential=sid/2023-11-14/redis/tc3_request,")
    assert headers["X-TC-Action"] == "DescribeProductInfo"
    assert headers["X-TC-Region"] == "ap-guangzhou"


def test_cleanup_orphans_purges_leaked_and_protects_user_resources():
    now = datetime.datetime(2026, 12, 9, 12, 0, 0, tzinfo=datetime.timezone.utc)
    actions: List[Tuple[str, str, Any]] = []

    def fake_caller(sid, skey, service, region, action, body=None):
        body = body or {}
        if service == "redis" and action == "DescribeInstances":
            return {
                "InstanceSet": [
                    {
                        "InstanceId": "crs-cur",
                        "InstanceName": "resp-tc-valkey-std-abc",
                        "BillingMode": 0,
                        "Status": 2,
                        "Createtime": "2026-12-09 19:58:00",
                        "InstanceTags": [{"TagKey": "run_id", "TagValue": "run-555"}],
                    },
                    {
                        "InstanceId": "crs-prod",
                        "InstanceName": "prod-main-redis",
                        "BillingMode": 0,
                        "Status": 2,
                        "Createtime": "2025-01-01 00:00:00",
                    },
                ]
            }
        if service == "redis" and action in ("DestroyPostpaidInstance", "CleanUpInstance"):
            actions.append((service, action, body["InstanceId"]))
            return {}
        if service == "cvm" and action == "DescribeInstances":
            return {"InstanceSet": []}
        if service == "cvm" and action == "DescribeKeyPairs":
            return {"KeyPairSet": []}
        if service == "vpc" and action == "DescribeSecurityGroups":
            return {"SecurityGroupSet": []}
        raise AssertionError(f"Unexpected call {service}.{action}")

    counts = tencent_infra.cleanup_orphans(
        "sid", "skey", "ap-guangzhou", run_id="run-555", caller=fake_caller, now=now
    )
    assert counts["redis"] == 1
    assert ("redis", "DestroyPostpaidInstance", "crs-cur") in actions
    assert ("redis", "CleanUpInstance", "crs-cur") in actions
    assert all(a[2] != "crs-prod" for a in actions)
