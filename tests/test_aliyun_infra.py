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
