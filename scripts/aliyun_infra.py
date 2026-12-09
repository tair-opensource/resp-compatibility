#!/usr/bin/env python3
"""Idempotent Alibaba Cloud network reuse and zero-leak orphan cleanup.

Design:
  - Free, stateless base networking (VPC / VSwitch / SecurityGroup) is reused
    across runs via `ensure-network` (find-or-create). If deleted manually, it
    is automatically recreated so the pipeline never breaks.
  - Paid / ephemeral compute & database resources (KVStore, Bastion ECS, SSH
    KeyPair, temporary /32 SSH rule) are created per run by Terraform and
    destroyed via `if: always()`; `cleanup-orphans` acts as a second safety net
    that immediately sweeps any resource left behind by the current `run_id`
    or by any prior crashed run older than 30 minutes.
"""

from __future__ import annotations

import argparse
import base64
import datetime
import hashlib
import hmac
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from typing import Any, Callable, Dict, List, Optional

SHARED_VPC_NAME = "resp-compat-shared-vpc"
SHARED_VPC_CIDR = "172.16.0.0/24"
SHARED_VSW_NAME = "resp-compat-shared-vsw"
SHARED_SG_NAME = "resp-compat-shared-sg"

EPHEMERAL_KV_PREFIXES = ("resp-tair-", "resp-redis-")
EPHEMERAL_ECS_PREFIX = "resp-compat-bastion-"
EPHEMERAL_KP_PREFIX = "resp-compat-kp-"

ENDPOINTS = {
    "vpc": ("https://vpc.aliyuncs.com/", "2016-04-28"),
    "ecs": ("https://ecs.aliyuncs.com/", "2014-05-26"),
    "r-kvstore": ("https://r-kvstore.aliyuncs.com/", "2015-01-01"),
}


def _percent_encode(val: Any) -> str:
    return urllib.parse.quote(str(val), safe="-_.~")


def call_aliyun_rpc(
    ak: str,
    sk: str,
    service: str,
    region: str,
    action: str,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Sign and execute an Alibaba Cloud RPC-style OpenAPI GET request."""
    endpoint, api_version = ENDPOINTS[service]
    params: Dict[str, str] = {
        "Format": "JSON",
        "Version": api_version,
        "AccessKeyId": ak,
        "SignatureMethod": "HMAC-SHA1",
        "Timestamp": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "SignatureVersion": "1.0",
        "SignatureNonce": str(uuid.uuid4()),
        "Action": action,
        "RegionId": region,
    }
    if extra:
        for k, v in extra.items():
            if v is not None:
                params[k] = str(v)

    canonical = "&".join(f"{_percent_encode(k)}={_percent_encode(params[k])}" for k in sorted(params))
    string_to_sign = f"GET&%2F&{_percent_encode(canonical)}"
    sig = base64.b64encode(
        hmac.new((sk + "&").encode("utf-8"), string_to_sign.encode("utf-8"), hashlib.sha1).digest()
    ).decode("utf-8")
    params["Signature"] = sig
    url = endpoint + "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"{service}.{action} HTTP {exc.code}: {body}") from exc


def _wait_until(
    check: Callable[[], Optional[Any]],
    label: str,
    timeout_sec: int = 90,
    interval_sec: int = 3,
) -> Any:
    deadline = time.monotonic() + timeout_sec
    while time.monotonic() < deadline:
        val = check()
        if val:
            return val
        time.sleep(interval_sec)
    raise TimeoutError(f"Timed out waiting for {label}")


def _parse_iso_utc(ts: str) -> Optional[datetime.datetime]:
    if not ts:
        return None
    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%MZ"):
        try:
            return datetime.datetime.strptime(ts, fmt).replace(tzinfo=datetime.timezone.utc)
        except ValueError:
            continue
    return None


def _is_stale_or_this_run(
    created_str: str,
    tags: Optional[List[Dict[str, str]]],
    run_id: str,
    min_age_min: float,
    now: datetime.datetime,
) -> bool:
    """Return True if resource belongs to current failed run_id or is older than min_age_min."""
    if run_id and tags:
        for t in tags:
            k = t.get("Key") or t.get("TagKey") or ""
            v = t.get("Value") or t.get("TagValue") or ""
            if k == "run_id" and v == run_id:
                return True
    created = _parse_iso_utc(created_str)
    if created is None:
        return False
    return (now - created).total_seconds() / 60.0 >= min_age_min


def ensure_network(
    ak: str,
    sk: str,
    region: str,
    zone_id: str,
    caller: Callable[..., Dict[str, Any]] = call_aliyun_rpc,
) -> Dict[str, str]:
    """Find or create the shared free VPC, VSwitch, and SecurityGroup."""
    # 1. VPC
    vpcs = caller(
        ak, sk, "vpc", region, "DescribeVpcs", {"VpcName": SHARED_VPC_NAME, "PageSize": 50}
    ).get("Vpcs", {}).get("Vpc", [])
    vpc = next((v for v in vpcs if v.get("VpcName") == SHARED_VPC_NAME), None)
    if vpc:
        vpc_id = vpc["VpcId"]
        print(f"[aliyun-infra] Reusing VPC {vpc_id} ({SHARED_VPC_NAME})", file=sys.stderr)
    else:
        created = caller(
            ak,
            sk,
            "vpc",
            region,
            "CreateVpc",
            {
                "VpcName": SHARED_VPC_NAME,
                "CidrBlock": SHARED_VPC_CIDR,
                "Description": "Shared free VPC for resp-compatibility CI",
                "Tag.1.Key": "managed_by",
                "Tag.1.Value": "resp-compatibility",
            },
        )
        vpc_id = created["VpcId"]
        print(f"[aliyun-infra] Created VPC {vpc_id} ({SHARED_VPC_NAME}), waiting...", file=sys.stderr)
        _wait_until(
            lambda: next(
                (
                    v
                    for v in caller(ak, sk, "vpc", region, "DescribeVpcs", {"VpcId": vpc_id})
                    .get("Vpcs", {})
                    .get("Vpc", [])
                    if v.get("Status") == "Available"
                ),
                None,
            ),
            f"VPC {vpc_id} Available",
        )

    # 2. VSwitch in target zone
    vsws = caller(
        ak,
        sk,
        "vpc",
        region,
        "DescribeVSwitches",
        {"VpcId": vpc_id, "ZoneId": zone_id, "PageSize": 50},
    ).get("VSwitches", {}).get("VSwitch", [])
    vsw = next((s for s in vsws if s.get("VSwitchName") == SHARED_VSW_NAME), None) or (
        vsws[0] if vsws else None
    )
    if vsw:
        vsw_id = vsw["VSwitchId"]
        print(f"[aliyun-infra] Reusing VSwitch {vsw_id} in {zone_id}", file=sys.stderr)
    else:
        created = caller(
            ak,
            sk,
            "vpc",
            region,
            "CreateVSwitch",
            {
                "VpcId": vpc_id,
                "ZoneId": zone_id,
                "CidrBlock": SHARED_VPC_CIDR,
                "VSwitchName": SHARED_VSW_NAME,
                "Description": "Shared free VSwitch for resp-compatibility CI",
                "Tag.1.Key": "managed_by",
                "Tag.1.Value": "resp-compatibility",
            },
        )
        vsw_id = created["VSwitchId"]
        print(f"[aliyun-infra] Created VSwitch {vsw_id}, waiting...", file=sys.stderr)
        _wait_until(
            lambda: next(
                (
                    s
                    for s in caller(ak, sk, "vpc", region, "DescribeVSwitches", {"VSwitchId": vsw_id})
                    .get("VSwitches", {})
                    .get("VSwitch", [])
                    if s.get("Status") == "Available"
                ),
                None,
            ),
            f"VSwitch {vsw_id} Available",
        )

    # 3. Security Group inside VPC (kept closed when idle; Terraform adds/removes /32 SSH rule per run)
    sgs = caller(
        ak,
        sk,
        "ecs",
        region,
        "DescribeSecurityGroups",
        {"VpcId": vpc_id, "SecurityGroupName": SHARED_SG_NAME, "PageSize": 50},
    ).get("SecurityGroups", {}).get("SecurityGroup", [])
    sg = next((g for g in sgs if g.get("SecurityGroupName") == SHARED_SG_NAME), None)
    if sg:
        sg_id = sg["SecurityGroupId"]
        print(f"[aliyun-infra] Reusing SecurityGroup {sg_id} ({SHARED_SG_NAME})", file=sys.stderr)
    else:
        created = caller(
            ak,
            sk,
            "ecs",
            region,
            "CreateSecurityGroup",
            {
                "VpcId": vpc_id,
                "SecurityGroupName": SHARED_SG_NAME,
                "Description": "Shared free SecurityGroup for resp-compatibility CI bastion",
                "Tag.1.Key": "managed_by",
                "Tag.1.Value": "resp-compatibility",
            },
        )
        sg_id = created["SecurityGroupId"]
        print(f"[aliyun-infra] Created SecurityGroup {sg_id} ({SHARED_SG_NAME})", file=sys.stderr)

    return {
        "vpc_id": vpc_id,
        "vpc_cidr": SHARED_VPC_CIDR,
        "vswitch_id": vsw_id,
        "security_group_id": sg_id,
    }


def cleanup_orphans(
    ak: str,
    sk: str,
    region: str,
    run_id: str = "",
    min_age_min: float = 30.0,
    caller: Callable[..., Dict[str, Any]] = call_aliyun_rpc,
    now: Optional[datetime.datetime] = None,
) -> Dict[str, int]:
    """Sweep any leaked ephemeral KVStore, Bastion ECS, SSH KeyPair, or stale SSH rule."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    counts = {"kvstore": 0, "ecs": 0, "keypair": 0, "sg_rule": 0}

    # 1. Leaked PostPaid KVStore instances (resp-tair-* / resp-redis-*)
    try:
        res = caller(ak, sk, "r-kvstore", region, "DescribeInstances", {"PageSize": 100})
        for inst in res.get("Instances", {}).get("KVStoreInstance", []):
            iid = inst.get("InstanceId", "")
            name = inst.get("InstanceName", "")
            if inst.get("ChargeType") != "PostPaid":
                continue
            if not name.startswith(EPHEMERAL_KV_PREFIXES):
                continue
            if inst.get("InstanceStatus") not in ("Normal", "Inactive"):
                continue
            tags = (inst.get("Tags") or {}).get("Tag", [])
            if not _is_stale_or_this_run(inst.get("CreateTime", ""), tags, run_id, min_age_min, now):
                continue
            print(f"[aliyun-infra] Sweeping leaked KVStore {iid} ({name})")
            try:
                caller(ak, sk, "r-kvstore", region, "DeleteInstance", {"InstanceId": iid})
                counts["kvstore"] += 1
            except Exception as exc:
                print(f"[aliyun-infra] DeleteInstance {iid} warning: {exc}")
    except Exception as exc:
        print(f"[aliyun-infra] DescribeInstances (kvstore) warning: {exc}")

    # 2. Leaked PostPaid Bastion ECS instances (resp-compat-bastion-*)
    try:
        res = caller(ak, sk, "ecs", region, "DescribeInstances", {"PageSize": 100})
        for inst in res.get("Instances", {}).get("Instance", []):
            iid = inst.get("InstanceId", "")
            name = inst.get("InstanceName", "")
            if inst.get("InstanceChargeType") != "PostPaid":
                continue
            if not name.startswith(EPHEMERAL_ECS_PREFIX):
                continue
            tags = (inst.get("Tags") or {}).get("Tag", [])
            if not _is_stale_or_this_run(inst.get("CreationTime", ""), tags, run_id, min_age_min, now):
                continue
            print(f"[aliyun-infra] Sweeping leaked Bastion ECS {iid} ({name})")
            try:
                caller(ak, sk, "ecs", region, "DeleteInstance", {"InstanceId": iid, "Force": "true"})
                counts["ecs"] += 1
            except Exception as exc:
                print(f"[aliyun-infra] DeleteInstance (ecs) {iid} warning: {exc}")
    except Exception as exc:
        print(f"[aliyun-infra] DescribeInstances (ecs) warning: {exc}")

    # 3. Leaked ephemeral SSH KeyPairs (resp-compat-kp-*)
    try:
        res = caller(ak, sk, "ecs", region, "DescribeKeyPairs", {"KeyPairName": f"{EPHEMERAL_KP_PREFIX}*", "PageSize": 50})
        stale_kps: List[str] = []
        for kp in res.get("KeyPairs", {}).get("KeyPair", []):
            name = kp.get("KeyPairName", "")
            if not name.startswith(EPHEMERAL_KP_PREFIX):
                continue
            tags = (kp.get("Tags") or {}).get("Tag", [])
            if _is_stale_or_this_run(kp.get("CreationTime", ""), tags, run_id, min_age_min, now):
                stale_kps.append(name)
        if stale_kps:
            print(f"[aliyun-infra] Sweeping leaked KeyPairs: {stale_kps}")
            caller(ak, sk, "ecs", region, "DeleteKeyPairs", {"KeyPairNames": json.dumps(stale_kps)})
            counts["keypair"] = len(stale_kps)
    except Exception as exc:
        print(f"[aliyun-infra] DescribeKeyPairs warning: {exc}")

    # 4. Stale /32 SSH rules left on resp-compat-shared-sg if Terraform crashed mid-run
    try:
        sgs = caller(
            ak, sk, "ecs", region, "DescribeSecurityGroups", {"SecurityGroupName": SHARED_SG_NAME, "PageSize": 20}
        ).get("SecurityGroups", {}).get("SecurityGroup", [])
        for sg in sgs:
            if sg.get("SecurityGroupName") != SHARED_SG_NAME:
                continue
            sg_id = sg["SecurityGroupId"]
            attrs = caller(ak, sk, "ecs", region, "DescribeSecurityGroupAttribute", {"SecurityGroupId": sg_id})
            for perm in attrs.get("Permissions", {}).get("Permission", []):
                if perm.get("Direction") != "ingress" or perm.get("PortRange") != "22/22":
                    continue
                desc = perm.get("Description", "")
                if run_id and f"run_id={run_id}" in desc:
                    should_revoke = True
                else:
                    should_revoke = _is_stale_or_this_run(perm.get("CreateTime", ""), None, "", min_age_min, now)
                if should_revoke:
                    print(f"[aliyun-infra] Revoking stale SSH rule {perm.get('SourceCidrIp')} on {sg_id}")
                    caller(
                        ak,
                        sk,
                        "ecs",
                        region,
                        "RevokeSecurityGroup",
                        {
                            "SecurityGroupId": sg_id,
                            "IpProtocol": perm.get("IpProtocol", "tcp").lower(),
                            "PortRange": "22/22",
                            "SourceCidrIp": perm.get("SourceCidrIp"),
                            "NicType": perm.get("NicType", "intranet"),
                            "Policy": perm.get("Policy", "accept").lower(),
                        },
                    )
                    counts["sg_rule"] += 1
    except Exception as exc:
        print(f"[aliyun-infra] SecurityGroup cleanup warning: {exc}")

    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description="Alibaba Cloud CI network reuse & orphan cleanup")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_net = sub.add_parser("ensure-network", help="Find or create shared free VPC/VSwitch/SG")
    p_net.add_argument("--github-output", default="", help="Write outputs to GITHUB_OUTPUT file")

    p_clean = sub.add_parser("cleanup-orphans", help="Sweep any leaked ephemeral resources")
    p_clean.add_argument("--run-id", default=os.environ.get("GITHUB_RUN_ID", ""), help="Current CI run_id")
    p_clean.add_argument("--min-age-min", type=float, default=30.0)

    args = parser.parse_args()
    ak = os.environ.get("ALI_ACCESS_KEY", "")
    sk = os.environ.get("ALI_SECRET_KEY", "")
    region = os.environ.get("ALI_REGION", "cn-hongkong") or "cn-hongkong"
    zone_id = os.environ.get("ALI_ZONE", "cn-hongkong-b") or "cn-hongkong-b"

    if not ak or not sk:
        print("[aliyun-infra] ALI_ACCESS_KEY / ALI_SECRET_KEY not set — skipping.", file=sys.stderr)
        return 0

    if args.cmd == "ensure-network":
        info = ensure_network(ak, sk, region, zone_id)
        if args.github_output:
            with open(args.github_output, "a", encoding="utf-8") as fh:
                for k, v in info.items():
                    fh.write(f"{k}={v}\n")
        print(json.dumps(info))
        return 0

    if args.cmd == "cleanup-orphans":
        counts = cleanup_orphans(ak, sk, region, run_id=args.run_id, min_age_min=args.min_age_min)
        print(f"[aliyun-infra] Cleanup summary: {json.dumps(counts)}")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
