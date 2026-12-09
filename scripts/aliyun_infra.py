#!/usr/bin/env python3
"""Idempotent Alibaba Cloud network reuse, dynamic SKU/version resolution,
Valkey Community provisioning, and zero-leak orphan cleanup.

Design:
  - Free, stateless base networking (VPC / VSwitch / SecurityGroup) is reused
    across runs via `ensure-network` (find-or-create). If deleted manually, it
    is automatically recreated so the pipeline never breaks.
  - `resolve-specs` dynamically queries `DescribeAvailableResource`, validates
    candidates with `DryRun=true`, and compares `DescribePrice` hourly rates to
    always pick the highest available version + cheapest valid PostPaid SKU for:
      * Alibaba Cloud Tair Enterprise DRAM (e.g. 8.1)
      * Alibaba Cloud Redis Community Edition (< 8.0, e.g. 7.0)
      * Alibaba Cloud Valkey Community Edition (>= 8.0, e.g. 8.1)
  - `provision-valkey` provisions Community Valkey (>= 8.0) via OpenAPI because
    `alicloud_kvstore_instance` in Terraform currently hardcodes an <= 7.0
    client-side validator.
  - `cleanup-orphans` sweeps any leaked `resp-tair-*`, `resp-redis-*`,
    `resp-valkey-*`, Bastion ECS, SSH KeyPair, or stale /32 SSH rule in
    `if: always()`.
"""

from __future__ import annotations

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import datetime
import hashlib
import hmac
import json
import os
import secrets
import string
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from typing import Any, Callable, Dict, List, Optional, Tuple

SHARED_VPC_NAME = "resp-compat-shared-vpc"
SHARED_VPC_CIDR = "172.16.0.0/24"
SHARED_VSW_NAME = "resp-compat-shared-vsw"
SHARED_SG_NAME = "resp-compat-shared-sg"

EPHEMERAL_KV_PREFIXES = ("resp-tair-", "resp-redis-", "resp-valkey-")
EPHEMERAL_ECS_PREFIX = "resp-compat-bastion-"
EPHEMERAL_KP_PREFIX = "resp-compat-kp-"

ENDPOINTS = {
    "vpc": ("https://vpc.aliyuncs.com/", "2016-04-28"),
    "ecs": ("https://ecs.aliyuncs.com/", "2014-05-26"),
    "r-kvstore": ("https://r-kvstore.aliyuncs.com/", "2015-01-01"),
}

FALLBACK_SPECS: Dict[str, str] = {
    "tair_version": "8.1",
    "tair_std_class": "tair.rdb.exnew.1g",
    "tair_cls_class": "tair.rdb.with.proxy.exnew.1g",
    "redis_version": "7.0",
    "redis_std_class": "redis.shard.micro.ce",
    "redis_cls_class": "redis.shard.with.proxy.small.ce",
    "valkey_version": "8.1",
    "valkey_std_class": "redis.shard.small.2.ce",
    "valkey_cls_class": "redis.shard.with.proxy.small.ce",
}


class AliyunAPIError(RuntimeError):
    """Structured error from an Alibaba Cloud RPC OpenAPI call."""

    def __init__(self, service: str, action: str, http_code: int, body: str) -> None:
        self.service = service
        self.action = action
        self.http_code = http_code
        self.body = body
        try:
            parsed = json.loads(body)
            self.code = str(parsed.get("Code", ""))
            self.message = str(parsed.get("Message", ""))
        except Exception:
            self.code = ""
            self.message = body
        super().__init__(f"{service}.{action} HTTP {http_code} ({self.code}): {self.message}")


def _percent_encode(val: Any) -> str:
    return urllib.parse.quote(str(val), safe="-_.~")


def call_aliyun_rpc(
    ak: str,
    sk: str,
    service: str,
    region: str,
    action: str,
    extra: Optional[Dict[str, Any]] = None,
    retries: int = 2,
) -> Dict[str, Any]:
    """Sign and execute an Alibaba Cloud RPC-style OpenAPI GET request."""
    endpoint, api_version = ENDPOINTS[service]
    last_exc: Optional[Exception] = None
    for attempt in range(retries + 1):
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
            with urllib.request.urlopen(url, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            if exc.code >= 500 and attempt < retries:
                time.sleep(2 * (attempt + 1))
                last_exc = AliyunAPIError(service, action, exc.code, body)
                continue
            raise AliyunAPIError(service, action, exc.code, body) from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            last_exc = exc
            if attempt < retries:
                time.sleep(2 * (attempt + 1))
                continue
            raise
    assert last_exc is not None
    raise last_exc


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


def _parse_version_tuple(version: str) -> Optional[Tuple[int, ...]]:
    parts = (version or "").strip().split(".")
    nums: List[int] = []
    for p in parts:
        if not p.isdigit():
            return None
        nums.append(int(p))
    return tuple(nums) if nums else None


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


def _generate_db_password(length: int = 16) -> str:
    """Generate a strong Alibaba Cloud KVStore password (upper, lower, digit, special)."""
    specials = "@#%*_+-="
    required = [
        secrets.choice(string.ascii_uppercase),
        secrets.choice(string.ascii_uppercase),
        secrets.choice(string.ascii_lowercase),
        secrets.choice(string.ascii_lowercase),
        secrets.choice(string.digits),
        secrets.choice(string.digits),
        secrets.choice(specials),
        secrets.choice(specials),
    ]
    alphabet = string.ascii_letters + string.digits + specials
    rest = [secrets.choice(alphabet) for _ in range(max(0, length - len(required)))]
    chars = required + rest
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)


def _extract_available_catalog(
    resp: Dict[str, Any],
    series_filter: Optional[str] = None,
) -> Dict[str, Dict[str, List[Tuple[int, str]]]]:
    """Parse DescribeAvailableResource into {version: {'std': [...], 'cls': [...]}}."""
    catalog: Dict[str, Dict[str, Dict[str, int]]] = {}
    for z in resp.get("AvailableZones", {}).get("AvailableZone", []):
        for eng in z.get("SupportedEngines", {}).get("SupportedEngine", []):
            for ed in eng.get("SupportedEditionTypes", {}).get("SupportedEditionType", []):
                for ser in ed.get("SupportedSeriesTypes", {}).get("SupportedSeriesType", []):
                    st = (ser.get("SeriesType") or "").lower()
                    if series_filter and st != series_filter.lower():
                        continue
                    for ver in ser.get("SupportedEngineVersions", {}).get("SupportedEngineVersion", []):
                        vstr = str(ver.get("Version") or "").strip()
                        if not _parse_version_tuple(vstr):
                            continue
                        entry = catalog.setdefault(vstr, {"std": {}, "cls": {}})
                        for arch in ver.get("SupportedArchitectureTypes", {}).get("SupportedArchitectureType", []):
                            for sh in arch.get("SupportedShardNumbers", {}).get("SupportedShardNumber", []):
                                for nt in sh.get("SupportedNodeTypes", {}).get("SupportedNodeType", []):
                                    for res in nt.get("AvailableResources", {}).get("AvailableResource", []):
                                        cls = str(res.get("InstanceClass") or "").strip()
                                        if not cls:
                                            continue
                                        cap = int(res.get("Capacity") or 999999)
                                        bucket = "cls" if ".with.proxy." in cls else "std"
                                        prev = entry[bucket].get(cls)
                                        if prev is None or cap < prev:
                                            entry[bucket][cls] = cap
    out: Dict[str, Dict[str, List[Tuple[int, str]]]] = {}
    for vstr, buckets in catalog.items():
        out[vstr] = {
            "std": sorted((cap, cls) for cls, cap in buckets["std"].items()),
            "cls": sorted((cap, cls) for cls, cap in buckets["cls"].items()),
        }
    return out


def _dry_run_ok(
    ak: str,
    sk: str,
    region: str,
    zone_id: str,
    vpc_id: str,
    vswitch_id: str,
    version: str,
    instance_class: str,
    is_tair: bool,
    shard_count: Optional[int],
    caller: Callable[..., Dict[str, Any]],
) -> bool:
    """Validate an instance class + engine version via DryRun=true (zero cost)."""
    action = "CreateTairInstance" if is_tair else "CreateInstance"
    params: Dict[str, Any] = {
        "ZoneId": zone_id,
        "VpcId": vpc_id,
        "VSwitchId": vswitch_id,
        "ChargeType": "PostPaid",
        "InstanceType": "tair_rdb" if is_tair else "Redis",
        "EngineVersion": version,
        "InstanceClass": instance_class,
        "DryRun": "true",
    }
    if shard_count and shard_count > 1:
        params["ShardCount"] = shard_count
    try:
        caller(ak, sk, "r-kvstore", region, action, params)
        return True
    except AliyunAPIError as exc:
        return exc.code == "DryRunOperation"
    except Exception:
        return False


def _query_hourly_price(
    ak: str,
    sk: str,
    region: str,
    zone_id: str,
    version: str,
    instance_class: str,
    shard_count: Optional[int],
    caller: Callable[..., Dict[str, Any]],
) -> Optional[float]:
    params: Dict[str, Any] = {
        "ZoneId": zone_id,
        "ChargeType": "PostPaid",
        "OrderType": "BUY",
        "Quantity": 1,
        "InstanceClass": instance_class,
        "EngineVersion": version,
    }
    if shard_count and shard_count > 1:
        params["ShardCount"] = shard_count
    try:
        resp = caller(ak, sk, "r-kvstore", region, "DescribePrice", params)
        amt = (resp.get("Order") or {}).get("TradeAmount")
        return float(amt) if amt is not None else None
    except Exception:
        return None


def _pick_cheapest_valid_class(
    ak: str,
    sk: str,
    region: str,
    zone_id: str,
    vpc_id: str,
    vswitch_id: str,
    version: str,
    candidates: List[Tuple[int, str]],
    is_tair: bool,
    shard_count: Optional[int],
    fallback: str,
    caller: Callable[..., Dict[str, Any]],
) -> str:
    """From capacity-sorted candidates, pick the genuinely valid & cheapest PostPaid class.

    Groups candidates by ascending memory capacity tier and stops as soon as the
    smallest valid capacity tier is found, probing candidates within a tier in
    parallel so discovery completes in a few seconds.
    """
    if not candidates:
        return fallback

    # Group by capacity tier (smallest memory first)
    tiers: List[Tuple[int, List[str]]] = []
    for cap, cls in candidates:
        if not tiers or tiers[-1][0] != cap:
            tiers.append((cap, [cls]))
        else:
            tiers[-1][1].append(cls)

    def _probe(cap: int, cls: str) -> Optional[Tuple[float, int, str]]:
        if not _dry_run_ok(
            ak, sk, region, zone_id, vpc_id, vswitch_id, version, cls, is_tair, shard_count, caller
        ):
            return None
        price = _query_hourly_price(ak, sk, region, zone_id, version, cls, shard_count, caller)
        return (price if price is not None else float(cap), cap, cls)

    for cap, cls_list in tiers[:4]:
        subset = cls_list[:5]
        if len(subset) == 1:
            res_list = [_probe(cap, subset[0])]
        else:
            with ThreadPoolExecutor(max_workers=min(4, len(subset))) as pool:
                res_list = list(pool.map(lambda c: _probe(cap, c), subset))
        valid = [r for r in res_list if r is not None]
        if valid:
            valid.sort()
            return valid[0][2]

    return fallback


def resolve_specs(
    ak: str,
    sk: str,
    region: str,
    zone_id: str,
    vpc_id: str,
    vswitch_id: str,
    caller: Callable[..., Dict[str, Any]] = call_aliyun_rpc,
) -> Dict[str, str]:
    """Dynamically pick highest available engine versions and cheapest PostPaid SKUs."""
    specs = dict(FALLBACK_SPECS)

    # 1. Tair Enterprise DRAM (highest available version, e.g. 8.1)
    try:
        tair_resp = caller(
            ak,
            sk,
            "r-kvstore",
            region,
            "DescribeAvailableResource",
            {"ZoneId": zone_id, "InstanceChargeType": "PostPaid", "ProductType": "Tair_rdb"},
        )
        tair_cat = _extract_available_catalog(tair_resp, series_filter="tair_rdb")
        tair_versions = sorted(tair_cat.keys(), key=lambda v: _parse_version_tuple(v) or (0,), reverse=True)
        for ver in tair_versions:
            std_cls = _pick_cheapest_valid_class(
                ak, sk, region, zone_id, vpc_id, vswitch_id, ver,
                tair_cat[ver]["std"], True, None, "", caller,
            )
            cls_cls = _pick_cheapest_valid_class(
                ak, sk, region, zone_id, vpc_id, vswitch_id, ver,
                tair_cat[ver]["cls"], True, 2, "", caller,
            )
            if std_cls and cls_cls:
                specs["tair_version"] = ver
                specs["tair_std_class"] = std_cls
                specs["tair_cls_class"] = cls_cls
                break
    except Exception as exc:
        print(f"[aliyun-infra] Tair spec discovery fallback ({exc})", file=sys.stderr)

    # 2. Community Edition OnECS: Redis (< 8.0) and Valkey (>= 8.0)
    try:
        ce_resp = caller(
            ak,
            sk,
            "r-kvstore",
            region,
            "DescribeAvailableResource",
            {"ZoneId": zone_id, "InstanceChargeType": "PostPaid", "ProductType": "OnECS"},
        )
        ce_cat = _extract_available_catalog(ce_resp)
        redis_versions = sorted(
            [v for v in ce_cat if (_parse_version_tuple(v) or (0,)) < (8, 0)],
            key=lambda v: _parse_version_tuple(v) or (0,),
            reverse=True,
        )
        valkey_versions = sorted(
            [v for v in ce_cat if (_parse_version_tuple(v) or (0,)) >= (8, 0)],
            key=lambda v: _parse_version_tuple(v) or (0,),
            reverse=True,
        )

        for ver in redis_versions:
            std_cls = _pick_cheapest_valid_class(
                ak, sk, region, zone_id, vpc_id, vswitch_id, ver,
                ce_cat[ver]["std"], False, None, "", caller,
            )
            cls_cls = _pick_cheapest_valid_class(
                ak, sk, region, zone_id, vpc_id, vswitch_id, ver,
                ce_cat[ver]["cls"], False, 2, "", caller,
            )
            if std_cls and cls_cls:
                specs["redis_version"] = ver
                specs["redis_std_class"] = std_cls
                specs["redis_cls_class"] = cls_cls
                break

        for ver in valkey_versions:
            std_cls = _pick_cheapest_valid_class(
                ak, sk, region, zone_id, vpc_id, vswitch_id, ver,
                ce_cat[ver]["std"], False, None, "", caller,
            )
            cls_cls = _pick_cheapest_valid_class(
                ak, sk, region, zone_id, vpc_id, vswitch_id, ver,
                ce_cat[ver]["cls"], False, 2, "", caller,
            )
            if std_cls and cls_cls:
                specs["valkey_version"] = ver
                specs["valkey_std_class"] = std_cls
                specs["valkey_cls_class"] = cls_cls
                break
    except Exception as exc:
        print(f"[aliyun-infra] Community spec discovery fallback ({exc})", file=sys.stderr)

    # Guarantee every Alibaba Cloud cluster spec is strictly proxy-mode (never direct-connect)
    for cls_key in ("tair_cls_class", "redis_cls_class", "valkey_cls_class"):
        if ".with.proxy." not in specs[cls_key]:
            specs[cls_key] = FALLBACK_SPECS[cls_key]

    print(
        f"[aliyun-infra] Resolved specs: "
        f"Tair {specs['tair_version']} ({specs['tair_std_class']} / {specs['tair_cls_class']}), "
        f"Redis {specs['redis_version']} ({specs['redis_std_class']} / {specs['redis_cls_class']}), "
        f"Valkey {specs['valkey_version']} ({specs['valkey_std_class']} / {specs['valkey_cls_class']})",
        file=sys.stderr,
    )
    return specs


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


def provision_valkey(
    ak: str,
    sk: str,
    region: str,
    zone_id: str,
    vpc_id: str,
    vswitch_id: str,
    vpc_cidr: str,
    version: str,
    std_class: str,
    cls_class: str,
    run_id: str,
    caller: Callable[..., Dict[str, Any]] = call_aliyun_rpc,
) -> List[Dict[str, Any]]:
    """Provision Alibaba Cloud Valkey Community Edition (Standalone + Proxy Cluster).

    Uses r-kvstore CreateInstance directly because Terraform `alicloud_kvstore_instance`
    currently restricts `engine_version` to <= 7.0 in its client-side validator.
    Both instances are tagged with `run_id` and always swept by `cleanup-orphans`.
    """
    if ".with.proxy." not in cls_class:
        raise ValueError(
            f"Alibaba Cloud Valkey Cluster must use a proxy-mode class (*.with.proxy.*), got: {cls_class}"
        )

    suffix = secrets.token_hex(3)
    password = _generate_db_password()

    targets = [
        {
            "name": f"resp-valkey-std-{suffix}",
            "product": "AliyunValkey",
            "display_name": "Alibaba Cloud Valkey",
            "instance_class": std_class,
            "shard_count": None,
            "cluster": False,
        },
        {
            "name": f"resp-valkey-cls-{suffix}",
            "product": "AliyunValkeyCluster",
            "display_name": "Alibaba Cloud Valkey Cluster",
            "instance_class": cls_class,
            "shard_count": 2,
            "cluster": True,
        },
    ]

    created: List[Tuple[Dict[str, Any], str]] = []
    for t in targets:
        params: Dict[str, Any] = {
            "ZoneId": zone_id,
            "VpcId": vpc_id,
            "VSwitchId": vswitch_id,
            "ChargeType": "PostPaid",
            "InstanceType": "Redis",
            "EngineVersion": version,
            "InstanceClass": t["instance_class"],
            "InstanceName": t["name"],
            "Password": password,
            "Tag.1.Key": "managed_by",
            "Tag.1.Value": "resp-compatibility",
            "Tag.2.Key": "run_id",
            "Tag.2.Value": run_id or "daily",
        }
        if t["shard_count"]:
            params["ShardCount"] = t["shard_count"]
        resp = caller(ak, sk, "r-kvstore", region, "CreateInstance", params)
        iid = resp["InstanceId"]
        print(
            f"[aliyun-infra] Created {t['display_name']} {version} ({t['instance_class']}): {iid}",
            file=sys.stderr,
        )
        created.append((t, iid))

    endpoints: List[Dict[str, Any]] = []
    for t, iid in created:
        attr = _wait_until(
            lambda iid=iid: next(
                (
                    inst
                    for inst in caller(
                        ak, sk, "r-kvstore", region, "DescribeInstanceAttribute", {"InstanceId": iid}
                    )
                    .get("Instances", {})
                    .get("DBInstanceAttribute", [])
                    if inst.get("InstanceStatus") == "Normal" and inst.get("ConnectionDomain")
                ),
                None,
            ),
            f"Valkey instance {iid} Normal",
            timeout_sec=600,
            interval_sec=10,
        )
        caller(
            ak,
            sk,
            "r-kvstore",
            region,
            "ModifySecurityIps",
            {"InstanceId": iid, "SecurityIps": vpc_cidr},
        )
        endpoints.append(
            {
                "product": t["product"],
                "display_name": t["display_name"],
                "provider": "aliyun",
                "host": attr["ConnectionDomain"],
                "port": int(attr.get("Port") or 6379),
                "password": password,
                "ssl": False,
                "cluster": t["cluster"],
                "cluster_proxy": t["cluster"],
                "version": version,
            }
        )
        print(f"[aliyun-infra] Valkey ready: {t['product']} ({iid})", file=sys.stderr)

    return endpoints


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

    # 1. Leaked PostPaid KVStore instances (resp-tair-* / resp-redis-* / resp-valkey-*)
    try:
        res = caller(ak, sk, "r-kvstore", region, "DescribeInstances", {"PageSize": 100})
        for inst in res.get("Instances", {}).get("KVStoreInstance", []):
            iid = inst.get("InstanceId", "")
            name = inst.get("InstanceName", "")
            if inst.get("ChargeType") != "PostPaid":
                continue
            if not name.startswith(EPHEMERAL_KV_PREFIXES):
                continue
            if inst.get("InstanceStatus") in ("Released", "Destroying", "Flushing"):
                continue
            tags = (inst.get("Tags") or {}).get("Tag", [])
            if not _is_stale_or_this_run(inst.get("CreateTime", ""), tags, run_id, min_age_min, now):
                continue
            print(f"[aliyun-infra] Sweeping KVStore {iid} ({name})")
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
    parser = argparse.ArgumentParser(description="Alibaba Cloud CI network reuse, dynamic SKU resolution & cleanup")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_net = sub.add_parser("ensure-network", help="Find or create shared free VPC/VSwitch/SG & resolve cheapest highest-version SKUs")
    p_net.add_argument("--github-output", default="", help="Write outputs to GITHUB_OUTPUT file")
    p_net.add_argument("--skip-specs", action="store_true", help="Skip dynamic SKU/version discovery")

    p_val = sub.add_parser("provision-valkey", help="Provision Alibaba Cloud Valkey Community Edition & append to endpoints JSON")
    p_val.add_argument("--vpc-id", required=True)
    p_val.add_argument("--vswitch-id", required=True)
    p_val.add_argument("--vpc-cidr", default=SHARED_VPC_CIDR)
    p_val.add_argument("--version", required=True)
    p_val.add_argument("--std-class", required=True)
    p_val.add_argument("--cls-class", required=True)
    p_val.add_argument("--run-id", default=os.environ.get("GITHUB_RUN_ID", "daily"))
    p_val.add_argument("--endpoints-file", required=True, help="JSON endpoints file to merge Valkey entries into")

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
        if not args.skip_specs:
            info.update(resolve_specs(ak, sk, region, zone_id, info["vpc_id"], info["vswitch_id"]))
        if args.github_output:
            with open(args.github_output, "a", encoding="utf-8") as fh:
                for k, v in info.items():
                    fh.write(f"{k}={v}\n")
        print(json.dumps(info))
        return 0

    if args.cmd == "provision-valkey":
        valkey_eps = provision_valkey(
            ak=ak,
            sk=sk,
            region=region,
            zone_id=zone_id,
            vpc_id=args.vpc_id,
            vswitch_id=args.vswitch_id,
            vpc_cidr=args.vpc_cidr,
            version=args.version,
            std_class=args.std_class,
            cls_class=args.cls_class,
            run_id=args.run_id,
        )
        existing: List[Dict[str, Any]] = []
        if os.path.exists(args.endpoints_file):
            with open(args.endpoints_file, "r", encoding="utf-8") as fh:
                existing = json.load(fh)
        merged = existing + valkey_eps
        with open(args.endpoints_file, "w", encoding="utf-8") as fh:
            json.dump(merged, fh, indent=2)
        print(f"[aliyun-infra] Merged {len(valkey_eps)} Valkey endpoints into {args.endpoints_file}", file=sys.stderr)
        return 0

    if args.cmd == "cleanup-orphans":
        counts = cleanup_orphans(ak, sk, region, run_id=args.run_id, min_age_min=args.min_age_min)
        print(f"[aliyun-infra] Cleanup summary: {json.dumps(counts)}")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
