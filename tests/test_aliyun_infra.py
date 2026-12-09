"""Unit tests for idempotent Alibaba Cloud network reuse and zero-leak cleanup."""

from __future__ import annotations

import datetime
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import aliyun_infra  # noqa: E402


def test_ensure_network_reuses_existing_resources():
    calls: List[Tuple[str, str]] = []

    def fake_caller(ak, sk, service, region, action, extra=None):
        calls.append((service, action))
        if action == "DescribeVpcs":
            return {"Vpcs": {"Vpc": [{"VpcId": "vpc-shared1", "VpcName": aliyun_infra.SHARED_VPC_NAME}]}}
        if action == "DescribeVSwitches":
            return {"VSwitches": {"VSwitch": [{"VSwitchId": "vsw-shared1", "VSwitchName": aliyun_infra.SHARED_VSW_NAME}]}}
        if action == "DescribeSecurityGroups":
            return {
                "SecurityGroups": {
                    "SecurityGroup": [{"SecurityGroupId": "sg-shared1", "SecurityGroupName": aliyun_infra.SHARED_SG_NAME}]
                }
            }
        raise AssertionError(f"Unexpected mutating call when resources exist: {service}.{action}")

    info = aliyun_infra.ensure_network("ak", "sk", "cn-hongkong", "cn-hongkong-b", caller=fake_caller)
    assert info == {
        "vpc_id": "vpc-shared1",
        "vpc_cidr": aliyun_infra.SHARED_VPC_CIDR,
        "vswitch_id": "vsw-shared1",
        "security_group_id": "sg-shared1",
    }
    assert calls == [
        ("vpc", "DescribeVpcs"),
        ("vpc", "DescribeVSwitches"),
        ("ecs", "DescribeSecurityGroups"),
    ]


def test_ensure_network_creates_when_missing():
    created: List[str] = []

    def fake_caller(ak, sk, service, region, action, extra=None):
        if action == "DescribeVpcs":
            if "VpcId" in (extra or {}):
                return {"Vpcs": {"Vpc": [{"VpcId": "vpc-new", "Status": "Available"}]}}
            return {"Vpcs": {"Vpc": []}}
        if action == "CreateVpc":
            created.append("vpc")
            return {"VpcId": "vpc-new"}
        if action == "DescribeVSwitches":
            if "VSwitchId" in (extra or {}):
                return {"VSwitches": {"VSwitch": [{"VSwitchId": "vsw-new", "Status": "Available"}]}}
            return {"VSwitches": {"VSwitch": []}}
        if action == "CreateVSwitch":
            created.append("vsw")
            return {"VSwitchId": "vsw-new"}
        if action == "DescribeSecurityGroups":
            return {"SecurityGroups": {"SecurityGroup": []}}
        if action == "CreateSecurityGroup":
            created.append("sg")
            return {"SecurityGroupId": "sg-new"}
        raise AssertionError(f"Unexpected call: {service}.{action}")

    info = aliyun_infra.ensure_network("ak", "sk", "cn-hongkong", "cn-hongkong-b", caller=fake_caller)
    assert info["vpc_id"] == "vpc-new"
    assert info["vswitch_id"] == "vsw-new"
    assert info["security_group_id"] == "sg-new"
    assert created == ["vpc", "vsw", "sg"]


def test_cleanup_orphans_sweeps_failed_and_stale_but_protects_active_and_user():
    now = datetime.datetime(2026, 12, 9, 12, 0, 0, tzinfo=datetime.timezone.utc)
    deleted: List[Tuple[str, Any]] = []

    def fake_caller(ak, sk, service, region, action, extra=None):
        extra = extra or {}
        if service == "r-kvstore" and action == "DescribeInstances":
            return {
                "Instances": {
                    "KVStoreInstance": [
                        # 1. Current failed run -> MUST delete immediately (even if age=2m)
                        {
                            "InstanceId": "r-cur",
                            "InstanceName": "resp-redis-std-aaa",
                            "ChargeType": "PostPaid",
                            "InstanceStatus": "Normal",
                            "CreateTime": "2026-12-09T11:58:00Z",
                            "Tags": {"Tag": [{"Key": "run_id", "Value": "run-999"}]},
                        },
                        # 2. Old crashed run (age=60m) -> MUST delete
                        {
                            "InstanceId": "r-old",
                            "InstanceName": "resp-tair-cls-bbb",
                            "ChargeType": "PostPaid",
                            "InstanceStatus": "Normal",
                            "CreateTime": "2026-12-09T11:00:00Z",
                            "Tags": {"Tag": [{"Key": "run_id", "Value": "run-111"}]},
                        },
                        # 3. Active concurrent run (age=5m, other run_id) -> MUST skip
                        {
                            "InstanceId": "r-active",
                            "InstanceName": "resp-tair-std-ccc",
                            "ChargeType": "PostPaid",
                            "InstanceStatus": "Normal",
                            "CreateTime": "2026-12-09T11:55:00Z",
                            "Tags": {"Tag": [{"Key": "run_id", "Value": "run-888"}]},
                        },
                        # 4. User's own instance -> MUST skip
                        {
                            "InstanceId": "r-user",
                            "InstanceName": "prod-redis-main",
                            "ChargeType": "PostPaid",
                            "InstanceStatus": "Normal",
                            "CreateTime": "2026-11-01T00:00:00Z",
                        },
                    ]
                }
            }
        if service == "r-kvstore" and action == "DeleteInstance":
            deleted.append(("kvstore", extra["InstanceId"]))
            return {}
        if service == "ecs" and action == "DescribeInstances":
            return {
                "Instances": {
                    "Instance": [
                        {
                            "InstanceId": "i-cur",
                            "InstanceName": "resp-compat-bastion-aaa",
                            "InstanceChargeType": "PostPaid",
                            "CreationTime": "2026-12-09T11:58Z",
                            "Tags": {"Tag": [{"TagKey": "run_id", "TagValue": "run-999"}]},
                        },
                        {
                            "InstanceId": "i-user",
                            "InstanceName": "my-prod-ecs",
                            "InstanceChargeType": "PostPaid",
                            "CreationTime": "2025-01-01T00:00Z",
                        },
                    ]
                }
            }
        if service == "ecs" and action == "DeleteInstance":
            deleted.append(("ecs", extra["InstanceId"]))
            return {}
        if service == "ecs" and action == "DescribeKeyPairs":
            return {
                "KeyPairs": {
                    "KeyPair": [
                        {
                            "KeyPairName": "resp-compat-kp-aaa",
                            "CreationTime": "2026-12-09T11:58:00Z",
                            "Tags": {"Tag": [{"TagKey": "run_id", "TagValue": "run-999"}]},
                        }
                    ]
                }
            }
        if service == "ecs" and action == "DeleteKeyPairs":
            deleted.append(("keypair", extra["KeyPairNames"]))
            return {}
        if service == "ecs" and action == "DescribeSecurityGroups":
            return {
                "SecurityGroups": {
                    "SecurityGroup": [{"SecurityGroupId": "sg-shared1", "SecurityGroupName": aliyun_infra.SHARED_SG_NAME}]
                }
            }
        if service == "ecs" and action == "DescribeSecurityGroupAttribute":
            return {
                "Permissions": {
                    "Permission": [
                        {
                            "Direction": "ingress",
                            "IpProtocol": "TCP",
                            "PortRange": "22/22",
                            "SourceCidrIp": "1.2.3.4/32",
                            "NicType": "intranet",
                            "Policy": "Accept",
                            "Description": "resp-compat run_id=run-999",
                            "CreateTime": "2026-12-09T11:58:00Z",
                        }
                    ]
                }
            }
        if service == "ecs" and action == "RevokeSecurityGroup":
            deleted.append(("sg_rule", extra["SourceCidrIp"]))
            return {}
        raise AssertionError(f"Unexpected call: {service}.{action}")

    counts = aliyun_infra.cleanup_orphans(
        "ak", "sk", "cn-hongkong", run_id="run-999", min_age_min=30.0, caller=fake_caller, now=now
    )
    assert counts == {"kvstore": 2, "ecs": 1, "keypair": 1, "sg_rule": 1}
    assert ("kvstore", "r-cur") in deleted
    assert ("kvstore", "r-old") in deleted
    assert ("kvstore", "r-active") not in deleted
    assert ("kvstore", "r-user") not in deleted
    assert ("ecs", "i-cur") in deleted
    assert ("ecs", "i-user") not in deleted
    assert ("sg_rule", "1.2.3.4/32") in deleted


def test_resolve_specs_picks_highest_versions_and_cheapest_valid_classes():
    def fake_caller(ak, sk, service, region, action, extra=None):
        extra = extra or {}
        if action == "DescribeAvailableResource" and extra.get("ProductType") == "Tair_rdb":
            return {
                "AvailableZones": {
                    "AvailableZone": [
                        {
                            "SupportedEngines": {
                                "SupportedEngine": [
                                    {
                                        "SupportedEditionTypes": {
                                            "SupportedEditionType": [
                                                {
                                                    "SupportedSeriesTypes": {
                                                        "SupportedSeriesType": [
                                                            {
                                                                "SeriesType": "tair_rdb",
                                                                "SupportedEngineVersions": {
                                                                    "SupportedEngineVersion": [
                                                                        {
                                                                            "Version": "7.0",
                                                                            "SupportedArchitectureTypes": {
                                                                                "SupportedArchitectureType": [
                                                                                    {
                                                                                        "SupportedShardNumbers": {
                                                                                            "SupportedShardNumber": [
                                                                                                {
                                                                                                    "SupportedNodeTypes": {
                                                                                                        "SupportedNodeType": [
                                                                                                            {
                                                                                                                "AvailableResources": {
                                                                                                                    "AvailableResource": [
                                                                                                                        {"InstanceClass": "tair.rdb.1g", "Capacity": 1024},
                                                                                                                        {"InstanceClass": "tair.rdb.with.proxy.1g", "Capacity": 1024},
                                                                                                                    ]
                                                                                                                }
                                                                                                            }
                                                                                                        ]
                                                                                                    }
                                                                                                }
                                                                                            ]
                                                                                        }
                                                                                    }
                                                                                ]
                                                                            },
                                                                        },
                                                                        {
                                                                            "Version": "8.1",
                                                                            "SupportedArchitectureTypes": {
                                                                                "SupportedArchitectureType": [
                                                                                    {
                                                                                        "SupportedShardNumbers": {
                                                                                            "SupportedShardNumber": [
                                                                                                {
                                                                                                    "SupportedNodeTypes": {
                                                                                                        "SupportedNodeType": [
                                                                                                            {
                                                                                                                "AvailableResources": {
                                                                                                                    "AvailableResource": [
                                                                                                                        {"InstanceClass": "tair.rdb.1g", "Capacity": 1024},
                                                                                                                        {"InstanceClass": "tair.rdb.exnew.1g", "Capacity": 1024},
                                                                                                                        {"InstanceClass": "tair.rdb.with.proxy.1g", "Capacity": 1024},
                                                                                                                        {"InstanceClass": "tair.rdb.with.proxy.exnew.1g", "Capacity": 1024},
                                                                                                                    ]
                                                                                                                }
                                                                                                            }
                                                                                                        ]
                                                                                                    }
                                                                                                }
                                                                                            ]
                                                                                        }
                                                                                    }
                                                                                ]
                                                                            },
                                                                        },
                                                                    ]
                                                                },
                                                            }
                                                        ]
                                                    }
                                                }
                                            ]
                                        }
                                    }
                                ]
                            }
                        }
                    ]
                }
            }
        if action == "DescribeAvailableResource" and extra.get("ProductType") == "OnECS":
            return {
                "AvailableZones": {
                    "AvailableZone": [
                        {
                            "SupportedEngines": {
                                "SupportedEngine": [
                                    {
                                        "SupportedEditionTypes": {
                                            "SupportedEditionType": [
                                                {
                                                    "SupportedSeriesTypes": {
                                                        "SupportedSeriesType": [
                                                            {
                                                                "SeriesType": "share",
                                                                "SupportedEngineVersions": {
                                                                    "SupportedEngineVersion": [
                                                                        {
                                                                            "Version": "7.0",
                                                                            "SupportedArchitectureTypes": {
                                                                                "SupportedArchitectureType": [
                                                                                    {
                                                                                        "SupportedShardNumbers": {
                                                                                            "SupportedShardNumber": [
                                                                                                {
                                                                                                    "SupportedNodeTypes": {
                                                                                                        "SupportedNodeType": [
                                                                                                            {
                                                                                                                "AvailableResources": {
                                                                                                                    "AvailableResource": [
                                                                                                                        {"InstanceClass": "redis.shard.micro.ce", "Capacity": 256},
                                                                                                                        {"InstanceClass": "redis.shard.small.2.ce", "Capacity": 1024},
                                                                                                                        {"InstanceClass": "redis.shard.with.proxy.small.ce", "Capacity": 1024},
                                                                                                                    ]
                                                                                                                }
                                                                                                            }
                                                                                                        ]
                                                                                                    }
                                                                                                }
                                                                                            ]
                                                                                        }
                                                                                    }
                                                                                ]
                                                                            },
                                                                        },
                                                                        {
                                                                            "Version": "8.1",
                                                                            "SupportedArchitectureTypes": {
                                                                                "SupportedArchitectureType": [
                                                                                    {
                                                                                        "SupportedShardNumbers": {
                                                                                            "SupportedShardNumber": [
                                                                                                {
                                                                                                    "SupportedNodeTypes": {
                                                                                                        "SupportedNodeType": [
                                                                                                            {
                                                                                                                "AvailableResources": {
                                                                                                                    "AvailableResource": [
                                                                                                                        {"InstanceClass": "redis.shard.micro.ce", "Capacity": 256},
                                                                                                                        {"InstanceClass": "redis.shard.small.ce", "Capacity": 1024},
                                                                                                                        {"InstanceClass": "redis.shard.small.2.ce", "Capacity": 1024},
                                                                                                                        {"InstanceClass": "redis.shard.with.proxy.small.ce", "Capacity": 1024},
                                                                                                                    ]
                                                                                                                }
                                                                                                            }
                                                                                                        ]
                                                                                                    }
                                                                                                }
                                                                                            ]
                                                                                        }
                                                                                    }
                                                                                ]
                                                                            },
                                                                        },
                                                                    ]
                                                                },
                                                            }
                                                        ]
                                                    }
                                                }
                                            ]
                                        }
                                    }
                                ]
                            }
                        }
                    ]
                }
            }
        if action in ("CreateInstance", "CreateTairInstance"):
            # Valkey 8.1 rejects micro.ce
            if extra.get("EngineVersion") == "8.1" and extra.get("InstanceClass") == "redis.shard.micro.ce":
                raise aliyun_infra.AliyunAPIError("r-kvstore", action, 400, '{"Code":"InvalidDBInstanceClass.NotFound"}')
            raise aliyun_infra.AliyunAPIError("r-kvstore", action, 400, '{"Code":"DryRunOperation"}')
        if action == "DescribePrice":
            prices = {
                "tair.rdb.1g": 0.61,
                "tair.rdb.exnew.1g": 0.21,
                "tair.rdb.with.proxy.1g": 1.46,
                "tair.rdb.with.proxy.exnew.1g": 0.46,
                "redis.shard.micro.ce": 0.08,
                "redis.shard.small.ce": 0.33,
                "redis.shard.small.2.ce": 0.28,
                "redis.shard.with.proxy.small.ce": 0.78,
            }
            return {"Order": {"TradeAmount": prices[extra["InstanceClass"]]}}
        raise AssertionError(f"Unexpected call {service}.{action}")

    specs = aliyun_infra.resolve_specs("ak", "sk", "cn-hongkong", "cn-hongkong-b", "vpc-1", "vsw-1", caller=fake_caller)
    assert specs["tair_version"] == "8.1"
    assert specs["tair_std_class"] == "tair.rdb.exnew.1g"
    assert specs["tair_cls_class"] == "tair.rdb.with.proxy.exnew.1g"
    assert specs["redis_version"] == "7.0"
    assert specs["redis_std_class"] == "redis.shard.micro.ce"
    assert specs["redis_cls_class"] == "redis.shard.with.proxy.small.ce"
    assert specs["valkey_version"] == "8.1"
    assert specs["valkey_std_class"] == "redis.shard.small.2.ce"
    assert specs["valkey_cls_class"] == "redis.shard.with.proxy.small.ce"
    # Every Alibaba Cloud cluster class MUST include proxy nodes (never direct-connect)
    assert ".with.proxy." in specs["tair_cls_class"]
    assert ".with.proxy." in specs["redis_cls_class"]
    assert ".with.proxy." in specs["valkey_cls_class"]


def test_provision_valkey_rejects_non_proxy_cluster_class():
    import pytest

    with pytest.raises(ValueError, match="proxy-mode"):
        aliyun_infra.provision_valkey(
            ak="ak",
            sk="sk",
            region="cn-hongkong",
            zone_id="cn-hongkong-b",
            vpc_id="vpc-1",
            vswitch_id="vsw-1",
            vpc_cidr="172.16.0.0/24",
            version="8.1",
            std_class="redis.shard.small.2.ce",
            cls_class="redis.shard.small.2.ce",
            run_id="run-1",
        )


def test_provision_all_and_teardown_all_parallel_openapi(tmp_path):
    deleted: List[Tuple[str, str]] = []
    whitelisted: List[str] = []

    def fake_caller(ak, sk, service, region, action, extra=None):
        extra = extra or {}
        if service == "ecs" and action == "AuthorizeSecurityGroup":
            return {}
        if service == "ecs" and action == "ImportKeyPair":
            return {"KeyPairName": extra["KeyPairName"]}
        if service == "ecs" and action == "DescribeAvailableResource":
            return {
                "AvailableZones": {
                    "AvailableZone": [
                        {
                            "AvailableResources": {
                                "AvailableResource": [
                                    {"SupportedResources": {"SupportedResource": [{"Status": "Available", "Value": "ecs.u2a-c1m2.large"}]}}
                                ]
                            }
                        }
                    ]
                }
            }
        if service == "ecs" and action == "DescribeImages":
            return {"Images": {"Image": [{"ImageId": "ubuntu_24_04_x64_20G_alibase_20261123.vhd", "CreationTime": "2026-11-23T00:00:00Z"}]}}
        if service == "ecs" and action == "RunInstances":
            return {"InstanceIdSets": {"InstanceIdSet": ["i-bastion-1"]}}
        if service == "ecs" and action == "DescribeInstances":
            if extra.get("InstanceIds"):
                return {"Instances": {"Instance": [{"InstanceId": "i-bastion-1", "Status": "Running", "PublicIpAddress": {"IpAddress": ["1.2.3.4"]}}]}}
            return {"Instances": {"Instance": []}}
        if service == "r-kvstore" and action in ("CreateTairInstance", "CreateInstance"):
            return {"InstanceId": f"r-{extra['InstanceName']}"}
        if service == "r-kvstore" and action == "DescribeInstanceAttribute":
            iid = extra["InstanceId"]
            return {"Instances": {"DBInstanceAttribute": [{"InstanceId": iid, "InstanceStatus": "Normal", "ConnectionDomain": f"{iid}.redis.rds.aliyuncs.com", "Port": 6379}]}}
        if service == "r-kvstore" and action == "ModifySecurityIps":
            whitelisted.append(extra["InstanceId"])
            return {}
        if service == "r-kvstore" and action == "DeleteInstance":
            deleted.append(("kvstore", extra["InstanceId"]))
            return {}
        if service == "ecs" and action == "DeleteInstance":
            deleted.append(("ecs", extra["InstanceId"]))
            return {}
        if service == "ecs" and action == "RevokeSecurityGroup":
            deleted.append(("sg_rule", extra["SourceCidrIp"]))
            return {}
        if service == "ecs" and action == "DeleteKeyPairs":
            deleted.append(("keypair", extra["KeyPairNames"]))
            return {}
        if action in ("DescribeInstances", "DescribeKeyPairs", "DescribeSecurityGroups"):
            return {}
        raise AssertionError(f"Unexpected call {service}.{action}")

    state_file = tmp_path / "state.json"
    res = aliyun_infra.provision_all(
        ak="ak",
        sk="sk",
        region="cn-hongkong",
        zone_id="cn-hongkong-b",
        vpc_id="vpc-1",
        vswitch_id="vsw-1",
        security_group_id="sg-1",
        vpc_cidr="172.16.0.0/24",
        runner_ip="9.9.9.9",
        ssh_public_key="ssh-rsa AAAAB3",
        specs=dict(aliyun_infra.FALLBACK_SPECS),
        run_id="run-fast",
        state_file=str(state_file),
        caller=fake_caller,
    )
    assert res["bastion_ip"] == "1.2.3.4"
    assert [e["product"] for e in res["endpoints"]] == [
        "AliyunTair",
        "AliyunTairCluster",
        "AliyunRedis",
        "AliyunRedisCluster",
        "AliyunValkey",
        "AliyunValkeyCluster",
    ]
    assert len(whitelisted) == 6
    assert state_file.exists()

    counts = aliyun_infra.teardown_all(
        ak="ak", sk="sk", region="cn-hongkong", state_file=str(state_file), run_id="run-fast", caller=fake_caller
    )
    assert counts["kvstore"] == 6
    assert counts["ecs"] == 1
    assert counts["keypair"] == 1
    assert counts["sg_rule"] == 1
