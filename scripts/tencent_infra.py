#!/usr/bin/env python3
"""Idempotent Tencent Cloud dynamic version/SKU discovery, shared free VPC reuse,
and zero-leak orphan cleanup (pure Python stdlib, TC3-HMAC-SHA256).

Design:
  - `prepare` calls TencentDB `DescribeProductInfo` across regions to dynamically
    discover the highest available PostPaid (按量付费) **Redis** Memory Edition
    (e.g. 7.0) and highest available **Valkey** Memory Edition (e.g. 9.0) in the
    same in-stock availability zone, choosing the cheapest purchasable memory,
    shard count, and replica count.
  - Reuses (or creates once) a shared free VPC (`resp-compat-shared-vpc`) and
    subnet (`resp-compat-shared-sub-<zone>`) in the chosen region/zone.
  - `cleanup-orphans` sweeps any leaked `resp-tc-*` TencentDB instances
    (including immediate `CleanUpInstance` recycle-bin purge), `resp-compat-bastion-*`
    CVMs, `resp_compat_*` KeyPairs, and `resp-compat-sg-*` SecurityGroups in
    `if: always()`.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import datetime
import hashlib
import hmac
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Callable, Dict, List, Optional, Tuple

SHARED_VPC_NAME = "resp-compat-shared-vpc"
SHARED_VPC_CIDR = "172.18.0.0/16"

EPHEMERAL_REDIS_PREFIX = "resp-tc-"
EPHEMERAL_CVM_PREFIX = "resp-compat-bastion-"
EPHEMERAL_KP_PREFIX = "resp_compat_"
EPHEMERAL_SG_PREFIX = "resp-compat-sg-"

SERVICES = {
    "redis": ("redis.tencentcloudapi.com", "2018-04-12"),
    "vpc": ("vpc.tencentcloudapi.com", "2017-03-12"),
    "cvm": ("cvm.tencentcloudapi.com", "2017-03-12"),
}

# Fallback mapping if API TypeName/Version omits explicit numeric version
KNOWN_TYPE_META: Dict[int, Tuple[str, str, bool]] = {
    # type_id: (engine, version, is_cluster)
    6: ("redis", "4.0", False),
    7: ("redis", "4.0", True),
    8: ("redis", "5.0", False),
    9: ("redis", "5.0", True),
    12: ("redis", "6.2", False),
    13: ("redis", "6.2", True),
    15: ("redis", "7.0", False),
    16: ("redis", "7.0", True),
    19: ("valkey", "8.0", False),
    20: ("valkey", "8.0", True),
    21: ("valkey", "9.0", False),
    22: ("valkey", "9.0", True),
}

# Preferred region search order when user's default region doesn't sell both Redis & Valkey
PREFERRED_REGIONS = [
    "ap-guangzhou",
    "ap-shanghai",
    "ap-beijing",
    "ap-hongkong",
    "ap-singapore",
    "ap-nanjing",
    "ap-chengdu",
]


class TencentAPIError(RuntimeError):
    """Structured error from Tencent Cloud API v3."""

    def __init__(self, service: str, action: str, code: str, message: str) -> None:
        self.service = service
        self.action = action
        self.code = code
        self.message = message
        super().__init__(f"tencent.{service}.{action} {code}: {message}")


def _hmac_sha256(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def sign_tc3_headers(
    secret_id: str,
    secret_key: str,
    service: str,
    host: str,
    action: str,
    version: str,
    region: str,
    payload: str,
    timestamp: Optional[int] = None,
) -> Dict[str, str]:
    """Build signed TC3-HMAC-SHA256 HTTP headers for Tencent Cloud API v3."""
    ts = int(timestamp if timestamp is not None else time.time())
    date = datetime.datetime.fromtimestamp(ts, tz=datetime.timezone.utc).strftime("%Y-%m-%d")
    content_type = "application/json; charset=utf-8"

    canonical_headers = f"content-type:{content_type}\nhost:{host}\nx-tc-action:{action.lower()}\n"
    signed_headers = "content-type;host;x-tc-action"
    hashed_payload = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    canonical_request = (
        f"POST\n/\n\n{canonical_headers}\n{signed_headers}\n{hashed_payload}"
    )

    credential_scope = f"{date}/{service}/tc3_request"
    hashed_canonical = hashlib.sha256(canonical_request.encode("utf-8")).hexdigest()
    string_to_sign = f"TC3-HMAC-SHA256\n{ts}\n{credential_scope}\n{hashed_canonical}"

    secret_date = _hmac_sha256(("TC3" + secret_key).encode("utf-8"), date)
    secret_service = _hmac_sha256(secret_date, service)
    secret_signing = _hmac_sha256(secret_service, "tc3_request")
    signature = hmac.new(
        secret_signing, string_to_sign.encode("utf-8"), hashlib.sha256
    ).hexdigest()

    authorization = (
        f"TC3-HMAC-SHA256 Credential={secret_id}/{credential_scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )
    headers = {
        "Authorization": authorization,
        "Content-Type": content_type,
        "Host": host,
        "X-TC-Action": action,
        "X-TC-Timestamp": str(ts),
        "X-TC-Version": version,
    }
    if region:
        headers["X-TC-Region"] = region
    return headers


def call_tencent_api(
    secret_id: str,
    secret_key: str,
    service: str,
    region: str,
    action: str,
    body: Optional[Dict[str, Any]] = None,
    retries: int = 2,
) -> Dict[str, Any]:
    """Execute a signed Tencent Cloud API v3 JSON POST request."""
    host, version = SERVICES[service]
    payload = json.dumps(body or {}, separators=(",", ":"))
    last_exc: Optional[Exception] = None
    for attempt in range(retries + 1):
        headers = sign_tc3_headers(
            secret_id, secret_key, service, host, action, version, region, payload
        )
        req = urllib.request.Request(
            f"https://{host}/",
            data=payload.encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            if exc.code >= 500 and attempt < retries:
                time.sleep(2 * (attempt + 1))
                last_exc = RuntimeError(f"tencent.{service}.{action} HTTP {exc.code}: {err_body}")
                continue
            raise RuntimeError(f"tencent.{service}.{action} HTTP {exc.code}: {err_body}") from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            last_exc = exc
            if attempt < retries:
                time.sleep(2 * (attempt + 1))
                continue
            raise
        response = data.get("Response") or {}
        if "Error" in response:
            err = response["Error"]
            code = str(err.get("Code", ""))
            msg = str(err.get("Message", ""))
            if code.startswith("InternalError") and attempt < retries:
                time.sleep(2 * (attempt + 1))
                last_exc = TencentAPIError(service, action, code, msg)
                continue
            raise TencentAPIError(service, action, code, msg)
        return response
    assert last_exc is not None
    raise last_exc


def _parse_version_tuple(version: str) -> Tuple[int, ...]:
    m = re.search(r"(\d+(?:\.\d+)+)", version or "")
    if not m:
        return (0,)
    return tuple(int(p) for p in m.group(1).split("."))


def _extract_version_str(version: str) -> str:
    m = re.search(r"(\d+(?:\.\d+)+)", version or "")
    return m.group(1) if m else ""


def _parse_mem_mb(raw_sizes: Optional[List[Any]]) -> List[int]:
    """Convert Tencent ShardSize/TotalSize strings (GB or MB) to sorted MB integers."""
    vals: List[int] = []
    for raw in raw_sizes or []:
        try:
            num = float(str(raw).strip())
        except ValueError:
            continue
        if num <= 0:
            continue
        mb = int(round(num * 1024)) if num < 128 else int(round(num))
        if mb >= 256:
            vals.append(mb)
    return sorted(set(vals))


def _parse_ints(raw_list: Optional[List[Any]], min_val: int = 1) -> List[int]:
    vals: List[int] = []
    for raw in raw_list or []:
        try:
            n = int(str(raw).strip())
        except ValueError:
            continue
        if n >= min_val:
            vals.append(n)
    return sorted(set(vals))


def _classify_product(prod: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Classify a DescribeProductInfo ProductConf entry into normalized metadata."""
    # PayMode "0" = PostPaid (按量付费); skip PrePaid ("1") or sold out
    if str(prod.get("PayMode", "")) != "0":
        return None
    if prod.get("Saleout"):
        return None

    try:
        type_id = int(prod.get("Type") or 0)
    except (TypeError, ValueError):
        return None
    if type_id < 2:
        return None

    text = f"{prod.get('Version', '')} {prod.get('TypeName', '')}".lower()
    # Skip non-memory / disk / Tendis / CKV / hybrid editions
    if any(k in text for k in ("ckv", "tendis", "ssd", "disk", "混合", "硬盘", "standalone", "单机")):
        return None

    known = KNOWN_TYPE_META.get(type_id)
    if "valkey" in text:
        engine = "valkey"
    elif "redis" in text:
        engine = "redis"
    elif known:
        engine = known[0]
    else:
        return None

    ver_str = _extract_version_str(str(prod.get("Version") or "")) or _extract_version_str(
        str(prod.get("TypeName") or "")
    )
    if not ver_str and known:
        ver_str = known[1]
    if not ver_str:
        return None

    shard_nums = _parse_ints(prod.get("ShardNum"), min_val=1)
    replica_nums = _parse_ints(prod.get("ReplicaNum"), min_val=1)
    shard_mems = _parse_mem_mb(prod.get("ShardSize")) or _parse_mem_mb(prod.get("TotalSize"))
    if not shard_mems:
        shard_mems = [1024]

    if "cluster" in text or "集群" in text:
        is_cluster = True
    elif "standard" in text or "标准" in text or "主从" in text:
        is_cluster = False
    elif known:
        is_cluster = known[2]
    else:
        is_cluster = bool(shard_nums and min(shard_nums) > 1)

    if is_cluster:
        # Tencent Terraform provider validates redis_shard_num in {1, 3, 5, 8, ...}
        valid_shards = [s for s in shard_nums if s >= 3]
        shard_num = valid_shards[0] if valid_shards else 3
    else:
        shard_num = 1

    replicas_num = replica_nums[0] if replica_nums else 1
    mem_size = shard_mems[0]

    return {
        "engine": engine,
        "version": ver_str,
        "version_tuple": _parse_version_tuple(ver_str),
        "is_cluster": is_cluster,
        "type_id": type_id,
        "mem_size": mem_size,
        "shard_num": shard_num,
        "replicas_num": replicas_num,
    }


def fetch_zone_cheapest_cvm(
    secret_id: str,
    secret_key: str,
    region: str,
    caller: Callable[..., Dict[str, Any]] = call_tencent_api,
) -> Dict[str, str]:
    """Return {zone_id: cheapest_in_stock_2c4g_instance_type} for PostPaid CVMs in region."""
    try:
        res = caller(
            secret_id,
            secret_key,
            "cvm",
            region,
            "DescribeZoneInstanceConfigInfos",
            {
                "Filters": [
                    {"Name": "instance-charge-type", "Values": ["POSTPAID_BY_HOUR"]},
                ]
            },
        )
    except Exception as exc:
        print(f"[tencent-infra] DescribeZoneInstanceConfigInfos ({region}) warning: {exc}", file=sys.stderr)
        return {}

    best_per_zone: Dict[str, Tuple[float, str]] = {}
    for item in res.get("InstanceTypeQuotaSet") or []:
        if str(item.get("Status") or "").upper() != "SELL":
            continue
        if int(item.get("Cpu") or 0) != 2 or int(item.get("Memory") or 0) != 4:
            continue
        itype = str(item.get("InstanceType") or "").strip()
        zone = str(item.get("Zone") or "").strip()
        fam = str(item.get("InstanceFamily") or itype.split(".")[0]).upper()
        if not itype or not zone:
            continue
        # Stick to standard x86 compute/general families compatible with Ubuntu 24.04 & CLOUD_BSSD
        if not (fam.startswith("S") or fam.startswith("M") or fam.startswith("C")):
            continue
        if fam.startswith("SR") or "ARM" in fam or "GPU" in fam or "BM" in fam:
            continue
        price_obj = item.get("Price") or {}
        try:
            price = float(price_obj.get("UnitPrice") or 9999.0)
        except (TypeError, ValueError):
            price = 9999.0
        prev = best_per_zone.get(zone)
        if prev is None or (price, itype) < prev:
            best_per_zone[zone] = (price, itype)

    return {z: it for z, (_, it) in best_per_zone.items()}


def select_best_zone_plan(
    product_info: Dict[str, Any],
    preferred_region: str = "",
    cvm_zones_by_region: Optional[Dict[str, Dict[str, str]]] = None,
) -> Dict[str, Any]:
    """Choose the best region+zone offering highest Redis & highest Valkey at cheapest PostPaid specs."""
    region_set = product_info.get("RegionSet") or []

    # Build per-(region, zone) catalog of highest version per (engine, is_cluster)
    candidates: List[Dict[str, Any]] = []
    max_redis_ver: Tuple[int, ...] = (0,)
    max_valkey_ver: Tuple[int, ...] = (0,)

    for reg in region_set:
        reg_id = str(reg.get("RegionId") or "").strip()
        if not reg_id:
            continue
        reg_cvm_map = (cvm_zones_by_region or {}).get(reg_id)
        for z in reg.get("ZoneSet") or []:
            zone_id = str(z.get("ZoneId") or "").strip()
            if not zone_id:
                continue
            # If CVM availability map was provided for this region, require an in-stock 2C4G CVM
            if reg_cvm_map is not None and zone_id not in reg_cvm_map:
                continue
            best: Dict[Tuple[str, bool], Dict[str, Any]] = {}
            for prod in z.get("ProductSet") or []:
                meta = _classify_product(prod)
                if not meta:
                    continue
                key = (meta["engine"], meta["is_cluster"])
                prev = best.get(key)
                # Prefer highest version; break ties by smallest memory & fewest shards/replicas
                if prev is None or (
                    meta["version_tuple"],
                    -meta["mem_size"],
                    -meta["shard_num"],
                    -meta["replicas_num"],
                ) > (
                    prev["version_tuple"],
                    -prev["mem_size"],
                    -prev["shard_num"],
                    -prev["replicas_num"],
                ):
                    best[key] = meta
            if not best:
                continue
            r_std = best.get(("redis", False))
            v_std = best.get(("valkey", False))
            if r_std and r_std["version_tuple"] > max_redis_ver:
                max_redis_ver = r_std["version_tuple"]
            if v_std and v_std["version_tuple"] > max_valkey_ver:
                max_valkey_ver = v_std["version_tuple"]
            bastion_type = reg_cvm_map.get(zone_id, "S5.MEDIUM4") if reg_cvm_map else "S5.MEDIUM4"
            candidates.append(
                {"region": reg_id, "zone": zone_id, "best": best, "bastion_instance_type": bastion_type}
            )

    if not candidates:
        # Safe fallback if API returns empty
        return {
            "region": preferred_region or "ap-guangzhou",
            "zone": f"{preferred_region or 'ap-guangzhou'}-6",
            "bastion_instance_type": "S5.MEDIUM4",
            "redis_version": "7.0",
            "redis_std_type_id": 17,
            "redis_std_mem_size": 1024,
            "redis_std_replicas_num": 1,
            "redis_cls_enabled": True,
            "redis_cls_type_id": 18,
            "redis_cls_mem_size": 1024,
            "redis_cls_shard_num": 3,
            "redis_cls_replicas_num": 1,
            "valkey_enabled": True,
            "valkey_version": "9.0",
            "valkey_std_type_id": 21,
            "valkey_std_mem_size": 1024,
            "valkey_std_replicas_num": 1,
            "valkey_cls_enabled": True,
            "valkey_cls_type_id": 22,
            "valkey_cls_mem_size": 1024,
            "valkey_cls_shard_num": 3,
            "valkey_cls_replicas_num": 1,
        }

    # Rank priority list of regions
    region_order: List[str] = []
    if preferred_region:
        region_order.append(preferred_region)
    for r in PREFERRED_REGIONS:
        if r not in region_order:
            region_order.append(r)

    def _score(entry: Dict[str, Any]) -> Tuple[Any, ...]:
        best = entry["best"]
        r_std = best.get(("redis", False))
        r_cls = best.get(("redis", True))
        v_std = best.get(("valkey", False))
        v_cls = best.get(("valkey", True))
        has_both = int(r_std is not None and v_std is not None)
        v_ver = v_std["version_tuple"] if v_std else (0,)
        r_ver = r_std["version_tuple"] if r_std else (0,)
        has_clusters = int(r_cls is not None) + int(v_cls is not None)
        reg = entry["region"]
        reg_rank = -(region_order.index(reg) if reg in region_order else len(region_order) + 1)
        total_mem = (r_std["mem_size"] if r_std else 0) + (v_std["mem_size"] if v_std else 0)
        return (has_both, v_ver, r_ver, has_clusters, reg_rank, -total_mem)

    chosen = max(candidates, key=_score)
    best = chosen["best"]
    r_std = best.get(("redis", False))
    r_cls = best.get(("redis", True))
    v_std = best.get(("valkey", False))
    v_cls = best.get(("valkey", True))

    # Only enable cluster if its version matches the standard version (avoid mixing old cluster with new std)
    if r_cls and r_std and r_cls["version_tuple"] != r_std["version_tuple"]:
        r_cls = None
    if v_cls and v_std and v_cls["version_tuple"] != v_std["version_tuple"]:
        v_cls = None

    plan: Dict[str, Any] = {
        "region": chosen["region"],
        "zone": chosen["zone"],
        "bastion_instance_type": chosen["bastion_instance_type"],
        "redis_version": r_std["version"] if r_std else "7.0",
        "redis_std_type_id": r_std["type_id"] if r_std else 17,
        "redis_std_mem_size": r_std["mem_size"] if r_std else 1024,
        "redis_std_replicas_num": r_std["replicas_num"] if r_std else 1,
        "redis_cls_enabled": r_cls is not None,
        "redis_cls_type_id": r_cls["type_id"] if r_cls else 18,
        "redis_cls_mem_size": r_cls["mem_size"] if r_cls else 1024,
        "redis_cls_shard_num": r_cls["shard_num"] if r_cls else 3,
        "redis_cls_replicas_num": r_cls["replicas_num"] if r_cls else 1,
        "valkey_enabled": v_std is not None,
        "valkey_version": v_std["version"] if v_std else "9.0",
        "valkey_std_type_id": v_std["type_id"] if v_std else 21,
        "valkey_std_mem_size": v_std["mem_size"] if v_std else 1024,
        "valkey_std_replicas_num": v_std["replicas_num"] if v_std else 1,
        "valkey_cls_enabled": v_cls is not None,
        "valkey_cls_type_id": v_cls["type_id"] if v_cls else 22,
        "valkey_cls_mem_size": v_cls["mem_size"] if v_cls else 1024,
        "valkey_cls_shard_num": v_cls["shard_num"] if v_cls else 3,
        "valkey_cls_replicas_num": v_cls["replicas_num"] if v_cls else 1,
    }
    return plan


def ensure_network(
    secret_id: str,
    secret_key: str,
    region: str,
    zone: str,
    caller: Callable[..., Dict[str, Any]] = call_tencent_api,
) -> Dict[str, str]:
    """Find or create reusable shared free VPC and Subnet in (region, zone)."""
    # 1. VPC
    vpcs = caller(
        secret_id,
        secret_key,
        "vpc",
        region,
        "DescribeVpcs",
        {"Filters": [{"Name": "vpc-name", "Values": [SHARED_VPC_NAME]}]},
    ).get("VpcSet") or []
    vpc = next((v for v in vpcs if v.get("VpcName") == SHARED_VPC_NAME), None)
    if vpc:
        vpc_id = vpc["VpcId"]
        print(f"[tencent-infra] Reusing VPC {vpc_id} ({SHARED_VPC_NAME}) in {region}", file=sys.stderr)
    else:
        created = caller(
            secret_id,
            secret_key,
            "vpc",
            region,
            "CreateVpc",
            {
                "VpcName": SHARED_VPC_NAME,
                "CidrBlock": SHARED_VPC_CIDR,
                "Tags": [{"Key": "managed_by", "Value": "resp-compatibility"}],
            },
        )
        vpc_id = created["Vpc"]["VpcId"]
        print(f"[tencent-infra] Created VPC {vpc_id} ({SHARED_VPC_NAME}) in {region}", file=sys.stderr)

    # 2. Subnet in target zone
    sub_name = f"resp-compat-sub-{zone}"
    subs = caller(
        secret_id,
        secret_key,
        "vpc",
        region,
        "DescribeSubnets",
        {
            "Filters": [
                {"Name": "vpc-id", "Values": [vpc_id]},
                {"Name": "zone", "Values": [zone]},
            ]
        },
    ).get("SubnetSet") or []
    sub = next((s for s in subs if s.get("SubnetName") == sub_name), None) or (subs[0] if subs else None)
    if sub:
        subnet_id = sub["SubnetId"]
        print(f"[tencent-infra] Reusing Subnet {subnet_id} in {zone}", file=sys.stderr)
    else:
        # Pick a deterministic non-overlapping /24 inside 172.18.0.0/16 based on zone suffix
        m = re.search(r"(\d+)$", zone)
        octet = (int(m.group(1)) % 200) + 10 if m else 10
        # Avoid colliding with any existing subnet CIDRs in this VPC
        all_subs = caller(
            secret_id,
            secret_key,
            "vpc",
            region,
            "DescribeSubnets",
            {"Filters": [{"Name": "vpc-id", "Values": [vpc_id]}]},
        ).get("SubnetSet") or []
        used = {s.get("CidrBlock", "") for s in all_subs}
        cidr = f"172.18.{octet}.0/24"
        while cidr in used and octet < 250:
            octet += 1
            cidr = f"172.18.{octet}.0/24"
        created = caller(
            secret_id,
            secret_key,
            "vpc",
            region,
            "CreateSubnet",
            {
                "VpcId": vpc_id,
                "SubnetName": sub_name,
                "CidrBlock": cidr,
                "Zone": zone,
                "Tags": [{"Key": "managed_by", "Value": "resp-compatibility"}],
            },
        )
        subnet_id = created["Subnet"]["SubnetId"]
        print(f"[tencent-infra] Created Subnet {subnet_id} ({cidr}) in {zone}", file=sys.stderr)

    return {"vpc_id": vpc_id, "subnet_id": subnet_id}


def _parse_tc_time(ts: str) -> Optional[datetime.datetime]:
    if not ts:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            dt = datetime.datetime.strptime(ts, fmt)
            if fmt.endswith("Z"):
                return dt.replace(tzinfo=datetime.timezone.utc)
            # TencentDB timestamps without Z are Asia/Shanghai (UTC+8)
            return dt.replace(tzinfo=datetime.timezone(datetime.timedelta(hours=8))).astimezone(
                datetime.timezone.utc
            )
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
    if run_id and tags:
        for t in tags:
            k = t.get("Key") or t.get("TagKey") or ""
            v = t.get("Value") or t.get("TagValue") or ""
            if k == "run_id" and v == run_id:
                return True
    created = _parse_tc_time(created_str)
    if created is None:
        return False
    return (now - created).total_seconds() / 60.0 >= min_age_min


def cleanup_orphans(
    secret_id: str,
    secret_key: str,
    region: str,
    run_id: str = "",
    min_age_min: float = 30.0,
    caller: Callable[..., Dict[str, Any]] = call_tencent_api,
    now: Optional[datetime.datetime] = None,
) -> Dict[str, int]:
    """Sweep any leaked TencentDB instances (incl. recycle bin), CVM bastions, KeyPairs & SGs."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    counts = {"redis": 0, "cvm": 0, "keypair": 0, "sg": 0}

    # 1. Leaked PostPaid TencentDB instances (resp-tc-*)
    try:
        res = caller(secret_id, secret_key, "redis", region, "DescribeInstances", {"Limit": 100})
        for inst in res.get("InstanceSet") or []:
            iid = str(inst.get("InstanceId") or "")
            name = str(inst.get("InstanceName") or "")
            if not name.startswith(EPHEMERAL_REDIS_PREFIX):
                continue
            # BillingMode 0 = PostPaid
            if inst.get("BillingMode") not in (0, "0", None):
                continue
            tags = inst.get("InstanceTags") or []
            if not _is_stale_or_this_run(str(inst.get("Createtime") or ""), tags, run_id, min_age_min, now):
                continue
            status = inst.get("Status")
            print(f"[tencent-infra] Sweeping TencentDB {iid} ({name}, status={status})")
            try:
                if status != -2:  # not yet isolated
                    caller(secret_id, secret_key, "redis", region, "DestroyPostpaidInstance", {"InstanceId": iid})
            except Exception as exc:
                print(f"[tencent-infra] DestroyPostpaidInstance {iid} warning: {exc}")
            try:
                caller(secret_id, secret_key, "redis", region, "CleanUpInstance", {"InstanceId": iid})
            except Exception as exc:
                print(f"[tencent-infra] CleanUpInstance {iid} warning: {exc}")
            counts["redis"] += 1
    except Exception as exc:
        print(f"[tencent-infra] DescribeInstances (redis) warning: {exc}")

    # 2. Leaked CVM bastions (resp-compat-bastion-*)
    try:
        res = caller(secret_id, secret_key, "cvm", region, "DescribeInstances", {"Limit": 100})
        to_terminate: List[str] = []
        for inst in res.get("InstanceSet") or []:
            iid = str(inst.get("InstanceId") or "")
            name = str(inst.get("InstanceName") or "")
            if not name.startswith(EPHEMERAL_CVM_PREFIX):
                continue
            if inst.get("InstanceChargeType") != "POSTPAID_BY_HOUR":
                continue
            tags = inst.get("Tags") or []
            if _is_stale_or_this_run(str(inst.get("CreatedTime") or ""), tags, run_id, min_age_min, now):
                to_terminate.append(iid)
        if to_terminate:
            print(f"[tencent-infra] Terminating leaked CVM bastions: {to_terminate}")
            caller(secret_id, secret_key, "cvm", region, "TerminateInstances", {"InstanceIds": to_terminate})
            counts["cvm"] = len(to_terminate)
    except Exception as exc:
        print(f"[tencent-infra] DescribeInstances (cvm) warning: {exc}")

    # 3. Leaked ephemeral KeyPairs (resp_compat_*)
    try:
        res = caller(secret_id, secret_key, "cvm", region, "DescribeKeyPairs", {"Limit": 100})
        kp_ids: List[str] = []
        for kp in res.get("KeyPairSet") or []:
            name = str(kp.get("KeyName") or "")
            if not name.startswith(EPHEMERAL_KP_PREFIX):
                continue
            if kp.get("AssociatedInstanceIds"):
                continue
            if _is_stale_or_this_run(str(kp.get("CreatedTime") or ""), None, "", min_age_min, now) or run_id:
                kp_ids.append(kp["KeyId"])
        if kp_ids:
            print(f"[tencent-infra] Sweeping leaked KeyPairs: {kp_ids}")
            caller(secret_id, secret_key, "cvm", region, "DeleteKeyPairs", {"KeyIds": kp_ids})
            counts["keypair"] = len(kp_ids)
    except Exception as exc:
        print(f"[tencent-infra] DescribeKeyPairs warning: {exc}")

    # 4. Leaked ephemeral SecurityGroups (resp-compat-sg-*)
    try:
        res = caller(secret_id, secret_key, "vpc", region, "DescribeSecurityGroups", {"Limit": "100"})
        for sg in res.get("SecurityGroupSet") or []:
            name = str(sg.get("SecurityGroupName") or "")
            if not name.startswith(EPHEMERAL_SG_PREFIX):
                continue
            tags = sg.get("TagSet") or []
            if not _is_stale_or_this_run(str(sg.get("CreatedTime") or ""), tags, run_id, min_age_min, now):
                continue
            sg_id = sg["SecurityGroupId"]
            try:
                caller(secret_id, secret_key, "vpc", region, "DeleteSecurityGroup", {"SecurityGroupId": sg_id})
                counts["sg"] += 1
            except Exception as exc:
                print(f"[tencent-infra] DeleteSecurityGroup {sg_id} warning: {exc}")
    except Exception as exc:
        print(f"[tencent-infra] DescribeSecurityGroups warning: {exc}")

    return counts


def teardown_fast(
    secret_id: str,
    secret_key: str,
    region: str,
    tfstate_path: str = "",
    run_id: str = "",
    caller: Callable[..., Dict[str, Any]] = call_tencent_api,
) -> Dict[str, int]:
    """Fast parallel async teardown of Tencent Cloud resources from tfstate + orphan sweep."""
    redis_ids: List[str] = []
    cvm_ids: List[str] = []
    kp_ids: List[str] = []
    sg_ids: List[str] = []

    if tfstate_path and os.path.exists(tfstate_path):
        try:
            state = json.load(open(tfstate_path, "r", encoding="utf-8"))
            for res in state.get("resources") or []:
                rtype = res.get("type", "")
                for inst in res.get("instances") or []:
                    attrs = inst.get("attributes") or {}
                    rid = str(attrs.get("id") or "")
                    if not rid:
                        continue
                    if rtype == "tencentcloud_redis_instance":
                        redis_ids.append(rid)
                    elif rtype == "tencentcloud_instance":
                        cvm_ids.append(rid)
                    elif rtype == "tencentcloud_key_pair":
                        kp_ids.append(rid)
                    elif rtype == "tencentcloud_security_group":
                        sg_ids.append(rid)
        except Exception as exc:
            print(f"[tencent-infra] Could not parse tfstate ({exc})", file=sys.stderr)

    counts = {"redis": 0, "cvm": 0, "keypair": 0, "sg": 0}

    def _del_redis(iid: str) -> int:
        try:
            caller(secret_id, secret_key, "redis", region, "DestroyPostpaidInstance", {"InstanceId": iid})
            print(f"[tencent-infra] Destroyed TencentDB {iid}", file=sys.stderr)
        except Exception as exc:
            print(f"[tencent-infra] DestroyPostpaidInstance {iid} warning: {exc}", file=sys.stderr)
        time.sleep(3)
        try:
            caller(secret_id, secret_key, "redis", region, "CleanUpInstance", {"InstanceId": iid})
        except Exception:
            pass
        return 1

    def _del_cvm() -> int:
        if not cvm_ids:
            return 0
        try:
            caller(secret_id, secret_key, "cvm", region, "TerminateInstances", {"InstanceIds": cvm_ids})
            print(f"[tencent-infra] Terminated CVM {cvm_ids}", file=sys.stderr)
            return len(cvm_ids)
        except Exception as exc:
            print(f"[tencent-infra] TerminateInstances warning: {exc}", file=sys.stderr)
            return 0

    with ThreadPoolExecutor(max_workers=6) as pool:
        r_futs = [pool.submit(_del_redis, iid) for iid in redis_ids]
        cvm_fut = pool.submit(_del_cvm)
        counts["redis"] = sum(f.result() for f in r_futs)
        counts["cvm"] = cvm_fut.result()

    if kp_ids:
        try:
            caller(secret_id, secret_key, "cvm", region, "DeleteKeyPairs", {"KeyIds": kp_ids})
            counts["keypair"] = len(kp_ids)
        except Exception:
            pass
    for sg_id in sg_ids:
        try:
            caller(secret_id, secret_key, "vpc", region, "DeleteSecurityGroup", {"SecurityGroupId": sg_id})
            counts["sg"] += 1
        except Exception:
            pass

    all_paid_cleaned = (
        bool(redis_ids or cvm_ids)
        and counts["redis"] == len(redis_ids)
        and counts["cvm"] == len(cvm_ids)
    )
    if not all_paid_cleaned:
        sweep = cleanup_orphans(secret_id, secret_key, region, run_id=run_id, caller=caller)
        for k in counts:
            counts[k] += sweep.get(k, 0)
    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description="Tencent Cloud CI dynamic discovery, VPC reuse & cleanup")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_prep = sub.add_parser("prepare", help="Discover highest Redis/Valkey versions, cheapest specs & shared VPC")
    p_prep.add_argument("--github-output", default="", help="Write key=value outputs to GITHUB_OUTPUT")

    p_td = sub.add_parser("teardown-fast", help="Fast parallel async teardown from tfstate + orphan sweep")
    p_td.add_argument("--region", default="", help="Target region")
    p_td.add_argument("--tfstate", default="terraform/tencent/terraform.tfstate")
    p_td.add_argument("--run-id", default=os.environ.get("GITHUB_RUN_ID", ""))

    p_clean = sub.add_parser("cleanup-orphans", help="Sweep any leaked Tencent Cloud resources")
    p_clean.add_argument("--region", default="", help="Target region to clean")
    p_clean.add_argument("--run-id", default=os.environ.get("GITHUB_RUN_ID", ""))
    p_clean.add_argument("--min-age-min", type=float, default=30.0)

    args = parser.parse_args()
    sid = os.environ.get("TENCENT_SECRET_ID") or os.environ.get("TENCENTCLOUD_SECRET_ID") or ""
    skey = os.environ.get("TENCENT_SECRET_KEY") or os.environ.get("TENCENTCLOUD_SECRET_KEY") or ""
    pref_region = os.environ.get("TENCENT_REGION", "") or ""

    if not sid or not skey:
        print("[tencent-infra] TENCENT_SECRET_ID / TENCENT_SECRET_KEY not set — skipping.", file=sys.stderr)
        return 0

    if args.cmd == "prepare":
        product_info = call_tencent_api(
            sid, skey, "redis", pref_region or "ap-guangzhou", "DescribeProductInfo", {}
        )
        # First find the top candidate region without CVM filter, then fetch real CVM stock for top regions
        prelim = select_best_zone_plan(product_info, preferred_region=pref_region)
        probe_regions: List[str] = []
        for r in [prelim["region"], pref_region, "ap-guangzhou", "ap-shanghai", "ap-beijing", "ap-hongkong"]:
            if r and r not in probe_regions:
                probe_regions.append(r)
        cvm_by_region: Dict[str, Dict[str, str]] = {}
        for r in probe_regions[:4]:
            zmap = fetch_zone_cheapest_cvm(sid, skey, r)
            if zmap:
                cvm_by_region[r] = zmap
                # Stop early once our top Redis+Valkey region has at least one matching in-stock CVM zone
                if r == prelim["region"]:
                    test_plan = select_best_zone_plan(
                        product_info, preferred_region=pref_region, cvm_zones_by_region=cvm_by_region
                    )
                    if test_plan["region"] == r and test_plan["zone"] in zmap:
                        break
        plan = select_best_zone_plan(
            product_info, preferred_region=pref_region, cvm_zones_by_region=cvm_by_region or None
        )
        net = ensure_network(sid, skey, plan["region"], plan["zone"])
        plan.update(net)
        print(
            f"[tencent-infra] Resolved plan in {plan['region']} / {plan['zone']} (bastion={plan['bastion_instance_type']}): "
            f"Redis {plan['redis_version']} (type={plan['redis_std_type_id']}, {plan['redis_std_mem_size']}MB, cls={plan['redis_cls_enabled']}/type={plan['redis_cls_type_id']}), "
            f"Valkey {plan['valkey_version']} (enabled={plan['valkey_enabled']}, type={plan['valkey_std_type_id']}, {plan['valkey_std_mem_size']}MB, cls={plan['valkey_cls_enabled']}/type={plan['valkey_cls_type_id']})",
            file=sys.stderr,
        )
        if args.github_output:
            with open(args.github_output, "a", encoding="utf-8") as fh:
                for k, v in plan.items():
                    val = str(v).lower() if isinstance(v, bool) else str(v)
                    fh.write(f"{k}={val}\n")
        print(json.dumps(plan))
        return 0

    if args.cmd == "teardown-fast":
        region = args.region or pref_region or "ap-guangzhou"
        counts = teardown_fast(sid, skey, region, tfstate_path=args.tfstate, run_id=args.run_id)
        print(f"[tencent-infra] Fast teardown summary ({region}): {json.dumps(counts)}")
        return 0

    if args.cmd == "cleanup-orphans":
        region = args.region or pref_region or "ap-guangzhou"
        counts = cleanup_orphans(sid, skey, region, run_id=args.run_id, min_age_min=args.min_age_min)
        print(f"[tencent-infra] Cleanup summary ({region}): {json.dumps(counts)}")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
