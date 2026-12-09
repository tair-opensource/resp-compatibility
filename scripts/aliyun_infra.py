#!/usr/bin/env python3
"""Idempotent Alibaba Cloud network reuse, ultra-fast parallel SKU/version resolution,
parallel OpenAPI provisioning/teardown, and zero-leak orphan cleanup.

Design:
  - Free, stateless base networking (VPC / VSwitch / SecurityGroup) is reused
    across runs via `ensure-network` (find-or-create).
  - `resolve-specs` queries `DescribeAvailableResource` (Tair_rdb + OnECS) and
    probes all 6 (product, mode) pairs concurrently with parallel DryRun +
    DescribePrice (~5-8s total), always selecting:
      * Alibaba Cloud Tair Enterprise DRAM (highest version, cheapest PostPaid)
      * Alibaba Cloud Redis Community Edition (< 8.0, cheapest PostPaid)
      * Alibaba Cloud Valkey Community Edition (>= 8.0, cheapest PostPaid)
    All cluster instances are strictly enforced to be proxy-mode (`*.with.proxy.*`,
    never direct-connect).
  - `provision-all` creates all 6 DB instances + ephemeral 2C4G Bastion ECS +
    ephemeral SSH KeyPair + /32 SSH rule in parallel via OpenAPI, persisting
    resource IDs immediately to `--state-file` before polling every 5s.
  - `teardown-all` fires parallel async `DeleteInstance` on all 6 DBs +
    `Force=true` Bastion delete + SG rule revoke + KeyPair delete (~4s total vs
    327s blocking Terraform destroy), followed by `cleanup-orphans` safety sweep.
"""

from __future__ import annotations

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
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

PREFERRED_BASTION_TYPES = (
    "ecs.e-c1m2.large",
    "ecs.u1-c1m2.large",
    "ecs.u2a-c1m2.large",
    "ecs.u2i-c1m2.large",
    "ecs.t6-c1m2.large",
    "ecs.c7a.large",
    "ecs.c6.large",
    "ecs.g7.large",
)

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
    retries: int = 1,
    timeout: int = 12,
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
            with urllib.request.urlopen(url, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            api_err = AliyunAPIError(service, action, exc.code, body)
            is_throttled = exc.code in (429, 503) or "Throttling" in api_err.code
            if (exc.code >= 500 or is_throttled) and attempt < retries:
                time.sleep(1.0 * (attempt + 1))
                last_exc = api_err
                continue
            raise api_err from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            last_exc = exc
            if attempt < retries:
                time.sleep(1.5 * (attempt + 1))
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

    Probes DryRun + DescribePrice in parallel across candidates in the smallest
    memory tier so discovery completes in ~1-2 round trips instead of dozens.
    """
    if not candidates:
        return fallback

    tiers: List[Tuple[int, List[str]]] = []
    for cap, cls in candidates:
        if not tiers or tiers[-1][0] != cap:
            tiers.append((cap, [cls]))
        else:
            tiers[-1][1].append(cls)

    def _probe(cap: int, cls: str) -> Optional[Tuple[float, int, str]]:
        # Fire DryRun and DescribePrice simultaneously (1 RTT instead of 2)
        with ThreadPoolExecutor(max_workers=2) as sub_pool:
            f_dry = sub_pool.submit(
                _dry_run_ok,
                ak, sk, region, zone_id, vpc_id, vswitch_id, version, cls, is_tair, shard_count, caller,
            )
            f_price = sub_pool.submit(
                _query_hourly_price, ak, sk, region, zone_id, version, cls, shard_count, caller
            )
            if not f_dry.result():
                return None
            price = f_price.result()
        return (price if price is not None else float(cap), cap, cls)

    for cap, cls_list in tiers[:4]:
        subset = cls_list[:4]
        if len(subset) == 1:
            res_list = [_probe(cap, subset[0])]
        else:
            with ThreadPoolExecutor(max_workers=len(subset)) as pool:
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
    """Dynamically pick highest available engine versions and cheapest PostPaid SKUs in parallel."""
    specs = dict(FALLBACK_SPECS)

    def _fetch_catalog(product_type: str, series_filter: Optional[str]) -> Dict[str, Dict[str, List[Tuple[int, str]]]]:
        resp = caller(
            ak,
            sk,
            "r-kvstore",
            region,
            "DescribeAvailableResource",
            {"ZoneId": zone_id, "InstanceChargeType": "PostPaid", "ProductType": product_type},
        )
        return _extract_available_catalog(resp, series_filter=series_filter)

    tair_cat: Dict[str, Dict[str, List[Tuple[int, str]]]] = {}
    ce_cat: Dict[str, Dict[str, List[Tuple[int, str]]]] = {}
    with ThreadPoolExecutor(max_workers=2) as pool:
        f_tair = pool.submit(_fetch_catalog, "Tair_rdb", "tair_rdb")
        f_ce = pool.submit(_fetch_catalog, "OnECS", None)
        try:
            tair_cat = f_tair.result()
        except Exception as exc:
            print(f"[aliyun-infra] Tair catalog fallback ({exc})", file=sys.stderr)
        try:
            ce_cat = f_ce.result()
        except Exception as exc:
            print(f"[aliyun-infra] Community catalog fallback ({exc})", file=sys.stderr)

    def _resolve_family(
        cat: Dict[str, Dict[str, List[Tuple[int, str]]]],
        versions: List[str],
        is_tair: bool,
    ) -> Optional[Tuple[str, str, str]]:
        for ver in versions:
            with ThreadPoolExecutor(max_workers=2) as sub_pool:
                f_std = sub_pool.submit(
                    _pick_cheapest_valid_class,
                    ak, sk, region, zone_id, vpc_id, vswitch_id, ver,
                    cat[ver]["std"], is_tair, None, "", caller,
                )
                f_cls = sub_pool.submit(
                    _pick_cheapest_valid_class,
                    ak, sk, region, zone_id, vpc_id, vswitch_id, ver,
                    cat[ver]["cls"], is_tair, 2, "", caller,
                )
                std_cls = f_std.result()
                cls_cls = f_cls.result()
            if std_cls and cls_cls:
                return ver, std_cls, cls_cls
        return None

    tair_versions = sorted(tair_cat.keys(), key=lambda v: _parse_version_tuple(v) or (0,), reverse=True)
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

    with ThreadPoolExecutor(max_workers=3) as pool:
        f_tair_r = pool.submit(_resolve_family, tair_cat, tair_versions, True)
        f_redis_r = pool.submit(_resolve_family, ce_cat, redis_versions, False)
        f_valkey_r = pool.submit(_resolve_family, ce_cat, valkey_versions, False)

        for prefix, fut in (("tair", f_tair_r), ("redis", f_redis_r), ("valkey", f_valkey_r)):
            try:
                res = fut.result()
                if res:
                    specs[f"{prefix}_version"], specs[f"{prefix}_std_class"], specs[f"{prefix}_cls_class"] = res
            except Exception as exc:
                print(f"[aliyun-infra] {prefix} spec probe fallback ({exc})", file=sys.stderr)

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

    # Query VSwitch and SecurityGroup in parallel
    def _ensure_vsw() -> str:
        vsws = caller(
            ak, sk, "vpc", region, "DescribeVSwitches", {"VpcId": vpc_id, "ZoneId": zone_id, "PageSize": 50}
        ).get("VSwitches", {}).get("VSwitch", [])
        vsw = next((s for s in vsws if s.get("VSwitchName") == SHARED_VSW_NAME), None) or (
            vsws[0] if vsws else None
        )
        if vsw:
            print(f"[aliyun-infra] Reusing VSwitch {vsw['VSwitchId']} in {zone_id}", file=sys.stderr)
            return vsw["VSwitchId"]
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
        return vsw_id

    def _ensure_sg() -> str:
        sgs = caller(
            ak, sk, "ecs", region, "DescribeSecurityGroups",
            {"VpcId": vpc_id, "SecurityGroupName": SHARED_SG_NAME, "PageSize": 50},
        ).get("SecurityGroups", {}).get("SecurityGroup", [])
        sg = next((g for g in sgs if g.get("SecurityGroupName") == SHARED_SG_NAME), None)
        if sg:
            print(f"[aliyun-infra] Reusing SecurityGroup {sg['SecurityGroupId']} ({SHARED_SG_NAME})", file=sys.stderr)
            return sg["SecurityGroupId"]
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
        return sg_id

    with ThreadPoolExecutor(max_workers=2) as pool:
        f_vsw = pool.submit(_ensure_vsw)
        f_sg = pool.submit(_ensure_sg)
        vsw_id = f_vsw.result()
        sg_id = f_sg.result()

    return {
        "vpc_id": vpc_id,
        "vpc_cidr": SHARED_VPC_CIDR,
        "vswitch_id": vsw_id,
        "security_group_id": sg_id,
    }


def _resolve_bastion_ecs_spec(
    ak: str,
    sk: str,
    region: str,
    zone_id: str,
    caller: Callable[..., Dict[str, Any]] = call_aliyun_rpc,
) -> Tuple[str, str]:
    """Resolve cheapest in-stock 2C4G PostPaid ECS type and latest Ubuntu 24.04 image in parallel."""
    def _get_type() -> str:
        avail = caller(
            ak,
            sk,
            "ecs",
            region,
            "DescribeAvailableResource",
            {
                "ZoneId": zone_id,
                "InstanceChargeType": "PostPaid",
                "DestinationResource": "InstanceType",
                "Cores": 2,
                "Memory": 4,
                "SystemDiskCategory": "cloud_essd",
            },
        )
        types: List[str] = []
        for z in avail.get("AvailableZones", {}).get("AvailableZone", []):
            for r in z.get("AvailableResources", {}).get("AvailableResource", []):
                for sr in r.get("SupportedResources", {}).get("SupportedResource", []):
                    if sr.get("Status") == "Available" and sr.get("Value"):
                        types.append(str(sr["Value"]))
        for pref in PREFERRED_BASTION_TYPES:
            if pref in types:
                return pref
        return types[0] if types else "ecs.c6.large"

    def _get_image() -> str:
        imgs = caller(
            ak,
            sk,
            "ecs",
            region,
            "DescribeImages",
            {
                "ImageOwnerAlias": "system",
                "OSType": "linux",
                "ImageName": "ubuntu_24_04_x64_20G_alibase_*",
                "PageSize": 20,
            },
        ).get("Images", {}).get("Image", [])
        imgs.sort(key=lambda i: (i.get("CreationTime") or "", i.get("ImageId") or ""), reverse=True)
        if not imgs:
            raise RuntimeError(f"No Ubuntu 24.04 system image found in {region}")
        return str(imgs[0]["ImageId"])

    with ThreadPoolExecutor(max_workers=2) as pool:
        f_t = pool.submit(_get_type)
        f_i = pool.submit(_get_image)
        return f_t.result(), f_i.result()


def provision_all(
    ak: str,
    sk: str,
    region: str,
    zone_id: str,
    vpc_id: str,
    vswitch_id: str,
    security_group_id: str,
    vpc_cidr: str,
    runner_ip: str,
    ssh_public_key: str,
    specs: Dict[str, str],
    run_id: str,
    state_file: str = "",
    bastion_ip_file: str = "",
    caller: Callable[..., Dict[str, Any]] = call_aliyun_rpc,
) -> Dict[str, Any]:
    """Provision all 6 Alibaba Cloud DBs (Tair, Redis, Valkey Std+ProxyCls) + Bastion in parallel.

    Much faster than Terraform (~2.5m vs ~6m) because all OpenAPI calls fire
    simultaneously and polling runs every 5s with immediate per-instance whitelist.
    """
    for cls_key in ("tair_cls_class", "redis_cls_class", "valkey_cls_class"):
        if ".with.proxy." not in specs[cls_key]:
            raise ValueError(
                f"Alibaba Cloud cluster spec {cls_key} must use proxy mode (*.with.proxy.*), got: {specs[cls_key]}"
            )

    suffix = secrets.token_hex(3)
    password = _generate_db_password()
    kp_name = f"resp-compat-kp-{suffix}"
    bastion_name = f"resp-compat-bastion-{suffix}"

    state: Dict[str, Any] = {
        "region": region,
        "run_id": run_id,
        "security_group_id": security_group_id,
        "runner_ip": runner_ip,
        "key_pair_name": kp_name,
        "bastion_id": "",
        "kv_ids": [],
    }

    def _save_state() -> None:
        if state_file:
            with open(state_file, "w", encoding="utf-8") as fh:
                json.dump(state, fh, indent=2)

    db_targets = [
        {
            "action": "CreateTairInstance",
            "instance_type": "tair_rdb",
            "name": f"resp-tair-std-{suffix}",
            "product": "AliyunTair",
            "display_name": "Alibaba Cloud Tair",
            "version": specs["tair_version"],
            "instance_class": specs["tair_std_class"],
            "shard_count": None,
            "cluster": False,
        },
        {
            "action": "CreateTairInstance",
            "instance_type": "tair_rdb",
            "name": f"resp-tair-cls-{suffix}",
            "product": "AliyunTairCluster",
            "display_name": "Alibaba Cloud Tair Cluster",
            "version": specs["tair_version"],
            "instance_class": specs["tair_cls_class"],
            "shard_count": 2,
            "cluster": True,
        },
        {
            "action": "CreateInstance",
            "instance_type": "Redis",
            "name": f"resp-redis-std-{suffix}",
            "product": "AliyunRedis",
            "display_name": "Alibaba Cloud Redis",
            "version": specs["redis_version"],
            "instance_class": specs["redis_std_class"],
            "shard_count": None,
            "cluster": False,
        },
        {
            "action": "CreateInstance",
            "instance_type": "Redis",
            "name": f"resp-redis-cls-{suffix}",
            "product": "AliyunRedisCluster",
            "display_name": "Alibaba Cloud Redis Cluster",
            "version": specs["redis_version"],
            "instance_class": specs["redis_cls_class"],
            "shard_count": 2,
            "cluster": True,
        },
        {
            "action": "CreateInstance",
            "instance_type": "Redis",
            "name": f"resp-valkey-std-{suffix}",
            "product": "AliyunValkey",
            "display_name": "Alibaba Cloud Valkey",
            "version": specs["valkey_version"],
            "instance_class": specs["valkey_std_class"],
            "shard_count": None,
            "cluster": False,
        },
        {
            "action": "CreateInstance",
            "instance_type": "Redis",
            "name": f"resp-valkey-cls-{suffix}",
            "product": "AliyunValkeyCluster",
            "display_name": "Alibaba Cloud Valkey Cluster",
            "version": specs["valkey_version"],
            "instance_class": specs["valkey_cls_class"],
            "shard_count": 2,
            "cluster": True,
        },
    ]

    def _create_bastion() -> str:
        # Prepare SG rule, KeyPair, and ECS spec concurrently
        with ThreadPoolExecutor(max_workers=3) as sub:
            f_sg = sub.submit(
                caller,
                ak, sk, "ecs", region, "AuthorizeSecurityGroup",
                {
                    "SecurityGroupId": security_group_id,
                    "IpProtocol": "tcp",
                    "PortRange": "22/22",
                    "SourceCidrIp": f"{runner_ip}/32",
                    "NicType": "intranet",
                    "Policy": "accept",
                    "Priority": 1,
                    "Description": f"resp-compat run_id={run_id}",
                },
            )
            f_kp = sub.submit(
                caller,
                ak, sk, "ecs", region, "ImportKeyPair",
                {
                    "KeyPairName": kp_name,
                    "PublicKeyBody": ssh_public_key,
                    "Tag.1.Key": "managed_by",
                    "Tag.1.Value": "resp-compatibility",
                    "Tag.2.Key": "run_id",
                    "Tag.2.Value": run_id or "daily",
                },
            )
            f_spec = sub.submit(_resolve_bastion_ecs_spec, ak, sk, region, zone_id, caller)
            f_sg.result()
            f_kp.result()
            itype, img_id = f_spec.result()

        resp = caller(
            ak,
            sk,
            "ecs",
            region,
            "RunInstances",
            {
                "ZoneId": zone_id,
                "VSwitchId": vswitch_id,
                "SecurityGroupId": security_group_id,
                "InstanceType": itype,
                "ImageId": img_id,
                "InstanceName": bastion_name,
                "InstanceChargeType": "PostPaid",
                "InternetChargeType": "PayByTraffic",
                "InternetMaxBandwidthOut": 10,
                "SystemDisk.Category": "cloud_essd",
                "KeyPairName": kp_name,
                "Amount": 1,
                "Tag.1.Key": "managed_by",
                "Tag.1.Value": "resp-compatibility",
                "Tag.2.Key": "run_id",
                "Tag.2.Value": run_id or "daily",
            },
        )
        bid = resp["InstanceIdSets"]["InstanceIdSet"][0]
        print(f"[aliyun-infra] Created Bastion ECS {bid} ({itype}, {img_id})", file=sys.stderr)
        return bid

    def _create_db(t: Dict[str, Any]) -> Tuple[Dict[str, Any], str]:
        params: Dict[str, Any] = {
            "ZoneId": zone_id,
            "VpcId": vpc_id,
            "VSwitchId": vswitch_id,
            "ChargeType": "PostPaid",
            "InstanceType": t["instance_type"],
            "EngineVersion": t["version"],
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
        # Single-replica speeds up provisioning and cuts ephemeral test cost
        if t["action"] == "CreateTairInstance":
            params["ReplicaCount"] = 1
        else:
            params["NodeType"] = "single"
        resp = caller(ak, sk, "r-kvstore", region, t["action"], params)
        iid = resp["InstanceId"]
        print(
            f"[aliyun-infra] Created {t['display_name']} {t['version']} ({t['instance_class']}): {iid}",
            file=sys.stderr,
        )
        return t, iid

    # Fire all 6 DB creations + Bastion ECS creation simultaneously
    created_dbs: List[Tuple[Dict[str, Any], str]] = []
    with ThreadPoolExecutor(max_workers=7) as pool:
        f_bastion = pool.submit(_create_bastion)
        f_dbs = [pool.submit(_create_db, t) for t in db_targets]
        state["bastion_id"] = f_bastion.result()
        for f in f_dbs:
            t, iid = f.result()
            created_dbs.append((t, iid))
            state["kv_ids"].append(iid)
        _save_state()

    def _wait_bastion_ip(bid: str) -> str:
        ip = _wait_until(
            lambda: next(
                (
                    (inst.get("PublicIpAddress") or {}).get("IpAddress", [None])[0]
                    for inst in caller(
                        ak, sk, "ecs", region, "DescribeInstances", {"InstanceIds": json.dumps([bid])}
                    )
                    .get("Instances", {})
                    .get("Instance", [])
                    if inst.get("Status") == "Running"
                    and (inst.get("PublicIpAddress") or {}).get("IpAddress")
                ),
                None,
            ),
            f"Bastion ECS {bid} Running + PublicIp",
            timeout_sec=180,
            interval_sec=3,
        )
        print(f"[aliyun-infra] Bastion ready: {bid} ({ip})", file=sys.stderr)
        if bastion_ip_file:
            tmp_path = bastion_ip_file + ".tmp"
            with open(tmp_path, "w", encoding="utf-8") as fh:
                fh.write(str(ip) + "\n")
            os.replace(tmp_path, bastion_ip_file)
        return str(ip)

    def _wait_db_ready(t: Dict[str, Any], iid: str) -> Dict[str, Any]:
        attr = _wait_until(
            lambda: next(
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
            f"{t['product']} ({iid}) Normal",
            timeout_sec=600,
            interval_sec=5,
        )
        caller(
            ak, sk, "r-kvstore", region, "ModifySecurityIps", {"InstanceId": iid, "SecurityIps": vpc_cidr}
        )
        print(f"[aliyun-infra] Ready: {t['product']} ({iid})", file=sys.stderr)
        return {
            "product": t["product"],
            "display_name": t["display_name"],
            "provider": "aliyun",
            "host": attr["ConnectionDomain"],
            "port": int(attr.get("Port") or 6379),
            "password": password,
            "ssl": False,
            "cluster": t["cluster"],
            "cluster_proxy": t["cluster"],
            "version": t["version"],
        }

    # Poll Bastion and all 6 DBs concurrently
    endpoints_by_product: Dict[str, Dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=7) as pool:
        f_bip = pool.submit(_wait_bastion_ip, state["bastion_id"])
        f_ready = [pool.submit(_wait_db_ready, t, iid) for t, iid in created_dbs]
        bastion_ip = f_bip.result()
        for f in as_completed(f_ready):
            ep = f.result()
            endpoints_by_product[ep["product"]] = ep

    ordered_endpoints = [endpoints_by_product[t["product"]] for t in db_targets if t["product"] in endpoints_by_product]
    return {"bastion_ip": bastion_ip, "endpoints": ordered_endpoints, "state": state}


def teardown_all(
    ak: str,
    sk: str,
    region: str,
    state_file: str = "",
    run_id: str = "",
    caller: Callable[..., Dict[str, Any]] = call_aliyun_rpc,
) -> Dict[str, int]:
    """Fast parallel async teardown of all ephemeral Alibaba Cloud resources + orphan sweep."""
    state: Dict[str, Any] = {}
    if state_file and os.path.exists(state_file):
        try:
            with open(state_file, "r", encoding="utf-8") as fh:
                state = json.load(fh)
        except Exception as exc:
            print(f"[aliyun-infra] Could not read state file {state_file}: {exc}", file=sys.stderr)

    deleted = {"kvstore": 0, "ecs": 0, "keypair": 0, "sg_rule": 0}
    kv_ids: List[str] = list(state.get("kv_ids") or [])
    bastion_id = str(state.get("bastion_id") or "")
    kp_name = str(state.get("key_pair_name") or "")
    sg_id = str(state.get("security_group_id") or "")
    runner_ip = str(state.get("runner_ip") or "")

    def _del_kv(iid: str) -> int:
        try:
            caller(ak, sk, "r-kvstore", region, "DeleteInstance", {"InstanceId": iid})
            print(f"[aliyun-infra] Deleted KVStore {iid}", file=sys.stderr)
            return 1
        except Exception as exc:
            print(f"[aliyun-infra] DeleteInstance {iid} warning: {exc}", file=sys.stderr)
            return 0

    def _del_ecs(bid: str) -> int:
        if not bid:
            return 0
        try:
            caller(ak, sk, "ecs", region, "DeleteInstance", {"InstanceId": bid, "Force": "true"})
            print(f"[aliyun-infra] Deleted Bastion ECS {bid}", file=sys.stderr)
            return 1
        except Exception as exc:
            print(f"[aliyun-infra] DeleteInstance (ecs) {bid} warning: {exc}", file=sys.stderr)
            return 0

    def _del_sg() -> int:
        if not sg_id or not runner_ip:
            return 0
        try:
            caller(
                ak, sk, "ecs", region, "RevokeSecurityGroup",
                {
                    "SecurityGroupId": sg_id,
                    "IpProtocol": "tcp",
                    "PortRange": "22/22",
                    "SourceCidrIp": f"{runner_ip}/32",
                    "NicType": "intranet",
                    "Policy": "accept",
                },
            )
            return 1
        except Exception as exc:
            print(f"[aliyun-infra] RevokeSecurityGroup warning: {exc}", file=sys.stderr)
            return 0

    with ThreadPoolExecutor(max_workers=8) as pool:
        kv_futs = [pool.submit(_del_kv, iid) for iid in kv_ids]
        ecs_fut = pool.submit(_del_ecs, bastion_id)
        sg_fut = pool.submit(_del_sg)
        deleted["kvstore"] = sum(f.result() for f in kv_futs)
        deleted["ecs"] = ecs_fut.result()
        deleted["sg_rule"] = sg_fut.result()

    if kp_name:
        try:
            caller(ak, sk, "ecs", region, "DeleteKeyPairs", {"KeyPairNames": json.dumps([kp_name])})
            deleted["keypair"] = 1
        except Exception as exc:
            print(f"[aliyun-infra] DeleteKeyPairs {kp_name} warning: {exc}", file=sys.stderr)

    # Only run full-region orphan scan if any tracked delete failed or state file was missing
    expected_kv = len(kv_ids)
    expected_ecs = 1 if bastion_id else 0
    expected_kp = 1 if kp_name else 0
    expected_sg = 1 if (sg_id and runner_ip) else 0
    all_cleaned = (
        bool(state)
        and deleted["kvstore"] == expected_kv
        and deleted["ecs"] == expected_ecs
        and deleted["keypair"] == expected_kp
        and deleted["sg_rule"] == expected_sg
    )
    if not all_cleaned:
        sweep = cleanup_orphans(ak, sk, region, run_id=run_id or str(state.get("run_id") or ""), caller=caller)
        for k in deleted:
            deleted[k] += sweep.get(k, 0)
    return deleted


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
    """Provision Alibaba Cloud Valkey Community Edition (Standalone + Proxy Cluster)."""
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

    def _create(t: Dict[str, Any]) -> Tuple[Dict[str, Any], str]:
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
        return t, resp["InstanceId"]

    with ThreadPoolExecutor(max_workers=2) as pool:
        created = list(pool.map(_create, targets))

    def _wait_one(pair: Tuple[Dict[str, Any], str]) -> Dict[str, Any]:
        t, iid = pair
        attr = _wait_until(
            lambda: next(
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
            interval_sec=5,
        )
        caller(ak, sk, "r-kvstore", region, "ModifySecurityIps", {"InstanceId": iid, "SecurityIps": vpc_cidr})
        return {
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

    with ThreadPoolExecutor(max_workers=2) as pool:
        return list(pool.map(_wait_one, created))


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

    # 4. Stale /32 SSH rules left on resp-compat-shared-sg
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
    parser = argparse.ArgumentParser(description="Alibaba Cloud CI fast parallel provisioning, network reuse & cleanup")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_net = sub.add_parser("ensure-network", help="Find or create shared free VPC/VSwitch/SG & resolve cheapest highest-version SKUs")
    p_net.add_argument("--github-output", default="", help="Write outputs to GITHUB_OUTPUT file")
    p_net.add_argument("--cache-file", default="", help="Optional JSON cache path to reuse resolved network+specs across runs")
    p_net.add_argument("--skip-specs", action="store_true", help="Skip dynamic SKU/version discovery")

    p_all = sub.add_parser("provision-all", help="Fast parallel OpenAPI provisioning of all 6 DBs + Bastion ECS")
    p_all.add_argument("--vpc-id", required=True)
    p_all.add_argument("--vswitch-id", required=True)
    p_all.add_argument("--security-group-id", required=True)
    p_all.add_argument("--vpc-cidr", default=SHARED_VPC_CIDR)
    p_all.add_argument("--runner-ip", required=True)
    p_all.add_argument("--ssh-public-key", required=True)
    p_all.add_argument("--tair-version", required=True)
    p_all.add_argument("--tair-std-class", required=True)
    p_all.add_argument("--tair-cls-class", required=True)
    p_all.add_argument("--redis-version", required=True)
    p_all.add_argument("--redis-std-class", required=True)
    p_all.add_argument("--redis-cls-class", required=True)
    p_all.add_argument("--valkey-version", required=True)
    p_all.add_argument("--valkey-std-class", required=True)
    p_all.add_argument("--valkey-cls-class", required=True)
    p_all.add_argument("--run-id", default=os.environ.get("GITHUB_RUN_ID", "daily"))
    p_all.add_argument("--state-file", default="/tmp/aliyun_state.json")
    p_all.add_argument("--bastion-ip-file", default="")
    p_all.add_argument("--endpoints-file", required=True)
    p_all.add_argument("--github-output", default="")

    p_td = sub.add_parser("teardown-all", help="Fast parallel async teardown of all ephemeral Alibaba Cloud resources")
    p_td.add_argument("--state-file", default="/tmp/aliyun_state.json")
    p_td.add_argument("--run-id", default=os.environ.get("GITHUB_RUN_ID", ""))

    p_val = sub.add_parser("provision-valkey", help="Provision Alibaba Cloud Valkey Community Edition & merge into endpoints JSON")
    p_val.add_argument("--vpc-id", required=True)
    p_val.add_argument("--vswitch-id", required=True)
    p_val.add_argument("--vpc-cidr", default=SHARED_VPC_CIDR)
    p_val.add_argument("--version", required=True)
    p_val.add_argument("--std-class", required=True)
    p_val.add_argument("--cls-class", required=True)
    p_val.add_argument("--run-id", default=os.environ.get("GITHUB_RUN_ID", "daily"))
    p_val.add_argument("--endpoints-file", required=True)

    p_clean = sub.add_parser("cleanup-orphans", help="Sweep any leaked ephemeral resources")
    p_clean.add_argument("--run-id", default=os.environ.get("GITHUB_RUN_ID", ""))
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
        info: Optional[Dict[str, str]] = None
        if args.cache_file and os.path.exists(args.cache_file):
            try:
                cached = json.load(open(args.cache_file, "r", encoding="utf-8"))
                if (
                    cached.get("region") == region
                    and cached.get("zone_id") == zone_id
                    and cached.get("vpc_id")
                    and cached.get("vswitch_id")
                    and cached.get("security_group_id")
                    and all(".with.proxy." in str(cached.get(k, "")) for k in ("tair_cls_class", "redis_cls_class", "valkey_cls_class"))
                ):
                    info = {k: str(v) for k, v in cached.items() if k not in ("region", "zone_id")}
                    print(f"[aliyun-infra] Loaded cached network & specs from {args.cache_file}", file=sys.stderr)
            except Exception:
                info = None
        if info is None:
            info = ensure_network(ak, sk, region, zone_id)
            if not args.skip_specs:
                info.update(resolve_specs(ak, sk, region, zone_id, info["vpc_id"], info["vswitch_id"]))
            if args.cache_file:
                os.makedirs(os.path.dirname(os.path.abspath(args.cache_file)), exist_ok=True)
                with open(args.cache_file, "w", encoding="utf-8") as fh:
                    json.dump({"region": region, "zone_id": zone_id, **info}, fh, indent=2)
        if args.github_output:
            with open(args.github_output, "a", encoding="utf-8") as fh:
                for k, v in info.items():
                    fh.write(f"{k}={v}\n")
        print(json.dumps(info))
        return 0

    if args.cmd == "provision-all":
        specs = {
            "tair_version": args.tair_version,
            "tair_std_class": args.tair_std_class,
            "tair_cls_class": args.tair_cls_class,
            "redis_version": args.redis_version,
            "redis_std_class": args.redis_std_class,
            "redis_cls_class": args.redis_cls_class,
            "valkey_version": args.valkey_version,
            "valkey_std_class": args.valkey_std_class,
            "valkey_cls_class": args.valkey_cls_class,
        }
        result = provision_all(
            ak=ak,
            sk=sk,
            region=region,
            zone_id=zone_id,
            vpc_id=args.vpc_id,
            vswitch_id=args.vswitch_id,
            security_group_id=args.security_group_id,
            vpc_cidr=args.vpc_cidr,
            runner_ip=args.runner_ip,
            ssh_public_key=args.ssh_public_key,
            specs=specs,
            run_id=args.run_id,
            state_file=args.state_file,
            bastion_ip_file=args.bastion_ip_file,
        )
        with open(args.endpoints_file, "w", encoding="utf-8") as fh:
            json.dump(result["endpoints"], fh, indent=2)
        if args.github_output:
            with open(args.github_output, "a", encoding="utf-8") as fh:
                fh.write(f"bastion_ip={result['bastion_ip']}\n")
        print(
            f"[aliyun-infra] Provisioned {len(result['endpoints'])} endpoints & bastion {result['bastion_ip']}",
            file=sys.stderr,
        )
        return 0

    if args.cmd == "teardown-all":
        counts = teardown_all(ak, sk, region, state_file=args.state_file, run_id=args.run_id)
        print(f"[aliyun-infra] Teardown summary: {json.dumps(counts)}")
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
        with open(args.endpoints_file, "w", encoding="utf-8") as fh:
            json.dump(existing + valkey_eps, fh, indent=2)
        return 0

    if args.cmd == "cleanup-orphans":
        counts = cleanup_orphans(ak, sk, region, run_id=args.run_id, min_age_min=args.min_age_min)
        print(f"[aliyun-infra] Cleanup summary: {json.dumps(counts)}")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
