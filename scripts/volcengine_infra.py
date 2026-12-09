#!/usr/bin/env python3
"""Idempotent Volcengine (火山引擎) dynamic Redis version/SKU discovery, shared
free VPC reuse, and zero-leak orphan cleanup (pure Python stdlib, HMAC-SHA256 v4).

Design:
  - `prepare` dynamically queries Volcengine Cache for Redis (`DescribeZones`,
    `DescribeParameterGroups`, `DescribeDBInstanceSpecs`) and ECS
    (`DescribeAvailableResource`, `DescribeInstanceTypes`) to select:
      * The highest available Redis Community Edition version (e.g. `7.0`)
      * The cheapest valid PostPaid Standard & Sharded Cluster specs (minimizing
        `shard_number * node_number * shard_capacity`, respecting Volcengine's
        constraint that `node_number=1` requires `shard_capacity >= 1024`)
      * An in-stock PostPaid 2C4G ECS bastion instance type in the exact zone
      * Reusable shared free VPC (`resp-compat-shared-vpc`) & Subnet
  - `cleanup-orphans` sweeps any leaked `resp-volc-*` Redis instances,
    `resp-compat-bastion-*` ECS, `resp-compat-eip-*` EIPs, `resp-compat-kp-*`
    KeyPairs, `resp-compat-sg-*` SecurityGroups, and `resp-compat-wl-*`
    AllowLists in `if: always()`.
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
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, List, Optional, Tuple

SHARED_VPC_NAME = "resp-compat-shared-vpc"
SHARED_VPC_CIDR = "172.16.0.0/16"

EPHEMERAL_REDIS_PREFIX = "resp-volc-"
EPHEMERAL_ECS_PREFIX = "resp-compat-bastion-"
EPHEMERAL_EIP_PREFIX = "resp-compat-eip-"
EPHEMERAL_KP_PREFIX = "resp-compat-kp-"
EPHEMERAL_SG_PREFIX = "resp-compat-sg-"
EPHEMERAL_WL_PREFIX = "resp-compat-wl-"

# Service metadata: (signing_service, api_version, default_method)
VOLC_SERVICES: Dict[str, Tuple[str, str, str]] = {
    "redis": ("Redis", "2020-12-07", "POST"),
    "ecs": ("ecs", "2020-04-01", "GET"),
    "vpc": ("vpc", "2020-04-01", "GET"),
}

# Preferred cheap 2C4G PostPaid ECS families in rough ascending cost order
PREFERRED_ECS_FAMILIES = (
    "ecs.e-c1m2.large",
    "ecs.c3i.large",
    "ecs.c3a.large",
    "ecs.g3a.large",
    "ecs.g3i.large",
    "ecs.c2i.large",
    "ecs.g2i.large",
    "ecs.g2a.large",
)


class VolcAPIError(RuntimeError):
    """Structured error from Volcengine OpenAPI."""

    def __init__(self, service: str, action: str, code: str, message: str) -> None:
        self.service = service
        self.action = action
        self.code = code
        self.message = message
        super().__init__(f"volc.{service}.{action} {code}: {message}")


def _hmac_sha256(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def _rfc3986_quote(val: Any) -> str:
    return urllib.parse.quote(str(val), safe="-_.~")


def _service_host(service_key: str, region: str) -> str:
    if service_key == "redis":
        return f"redis.{region}.volcengineapi.com"
    return "open.volcengineapi.com"


def sign_volc_v4_headers(
    ak: str,
    sk: str,
    signing_service: str,
    region: str,
    host: str,
    method: str,
    query_params: Dict[str, str],
    body_bytes: bytes,
    content_type: str = "",
    now: Optional[datetime.datetime] = None,
) -> Tuple[str, Dict[str, str]]:
    """Sign a Volcengine OpenAPI request using HMAC-SHA256 v4."""
    dt = now or datetime.datetime.now(datetime.timezone.utc)
    x_date = dt.strftime("%Y%m%dT%H%M%SZ")
    short_date = dt.strftime("%Y%m%d")

    canonical_query = "&".join(
        f"{_rfc3986_quote(k)}={_rfc3986_quote(query_params[k])}"
        for k in sorted(query_params)
    )
    payload_hash = hashlib.sha256(body_bytes).hexdigest()

    headers_to_sign: Dict[str, str] = {
        "host": host,
        "x-content-sha256": payload_hash,
        "x-date": x_date,
    }
    if content_type:
        headers_to_sign["content-type"] = content_type

    signed_keys = sorted(headers_to_sign.keys())
    canonical_headers = "".join(f"{k}:{headers_to_sign[k]}\n" for k in signed_keys)
    signed_headers = ";".join(signed_keys)

    canonical_request = (
        f"{method}\n/\n{canonical_query}\n{canonical_headers}\n{signed_headers}\n{payload_hash}"
    )
    credential_scope = f"{short_date}/{region}/{signing_service}/request"
    string_to_sign = (
        f"HMAC-SHA256\n{x_date}\n{credential_scope}\n"
        f"{hashlib.sha256(canonical_request.encode('utf-8')).hexdigest()}"
    )

    k_date = _hmac_sha256(sk.encode("utf-8"), short_date)
    k_region = _hmac_sha256(k_date, region)
    k_service = _hmac_sha256(k_region, signing_service)
    k_signing = _hmac_sha256(k_service, "request")
    signature = hmac.new(k_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

    auth = (
        f"HMAC-SHA256 Credential={ak}/{credential_scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )
    out_headers: Dict[str, str] = {
        "Host": host,
        "X-Date": x_date,
        "X-Content-Sha256": payload_hash,
        "Authorization": auth,
    }
    if content_type:
        out_headers["Content-Type"] = content_type
    return canonical_query, out_headers


def call_volc_api(
    ak: str,
    sk: str,
    service_key: str,
    region: str,
    action: str,
    params: Optional[Dict[str, Any]] = None,
    method: Optional[str] = None,
    retries: int = 2,
) -> Dict[str, Any]:
    """Execute a signed Volcengine OpenAPI request and return its Result dict."""
    signing_service, api_version, default_method = VOLC_SERVICES[service_key]
    http_method = (method or default_method).upper()
    host = _service_host(service_key, region)

    query: Dict[str, str] = {"Action": action, "Version": api_version}
    body_bytes = b""
    content_type = ""

    if http_method == "POST":
        body_bytes = json.dumps(params or {}, separators=(",", ":")).encode("utf-8")
        content_type = "application/json; charset=utf-8"
    else:
        for k, v in (params or {}).items():
            if v is None:
                continue
            if isinstance(v, list):
                for idx, item in enumerate(v, 1):
                    query[f"{k}.{idx}"] = str(item)
            else:
                query[k] = str(v)

    last_exc: Optional[Exception] = None
    for attempt in range(retries + 1):
        canonical_query, headers = sign_volc_v4_headers(
            ak, sk, signing_service, region, host, http_method, query, body_bytes, content_type
        )
        url = f"https://{host}/?{canonical_query}"
        req = urllib.request.Request(
            url,
            data=body_bytes if http_method == "POST" else None,
            headers=headers,
            method=http_method,
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            if exc.code >= 500 and attempt < retries:
                time.sleep(2 * (attempt + 1))
                last_exc = RuntimeError(f"volc.{service_key}.{action} HTTP {exc.code}: {err_body}")
                continue
            try:
                parsed = json.loads(err_body)
                err = (parsed.get("ResponseMetadata") or {}).get("Error") or {}
                raise VolcAPIError(
                    service_key,
                    action,
                    str(err.get("Code", exc.code)),
                    str(err.get("Message", err_body)),
                ) from exc
            except VolcAPIError:
                raise
            except Exception:
                raise RuntimeError(f"volc.{service_key}.{action} HTTP {exc.code}: {err_body}") from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            last_exc = exc
            if attempt < retries:
                time.sleep(2 * (attempt + 1))
                continue
            raise

        meta = data.get("ResponseMetadata") or {}
        if "Error" in meta:
            err = meta["Error"]
            code = str(err.get("Code", ""))
            msg = str(err.get("Message", ""))
            if code.startswith("InternalError") and attempt < retries:
                time.sleep(2 * (attempt + 1))
                last_exc = VolcAPIError(service_key, action, code, msg)
                continue
            raise VolcAPIError(service_key, action, code, msg)
        return data.get("Result") or {}

    assert last_exc is not None
    raise last_exc


def _parse_version_tuple(version: str) -> Tuple[int, ...]:
    m = re.search(r"(\d+(?:\.\d+)+)", version or "")
    if not m:
        return (0,)
    return tuple(int(p) for p in m.group(1).split("."))


def select_cheapest_redis_specs(
    specs_list: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Select cheapest valid Standard & Cluster PostPaid specs from DescribeDBInstanceSpecs.

    Respects Volcengine's documented constraint: `node_number == 1` cannot use
    `shard_capacity == 256` (minimum 1024 MiB); `sharded_cluster == 1` requires
    `shard_capacity >= 1024`. Minimizes total memory footprint
    (`shard_number * node_number * shard_capacity`).
    """
    best_std: Optional[Tuple[Tuple[int, int, int], Dict[str, int]]] = None
    best_cls: Optional[Tuple[Tuple[int, int, int], Dict[str, int]]] = None

    for item in specs_list or []:
        arch = str(item.get("ArchType") or "").lower()
        is_cluster = "cluster" in arch and "no" not in arch and "standard" not in arch
        node_nums = sorted(int(n) for n in (item.get("NodeNumbers") or []) if int(n) >= 1)
        shard_nums = sorted(int(s) for s in (item.get("ShardNumbers") or []) if int(s) >= 1)
        caps = sorted(
            int(c.get("ShardCapacity"))
            for c in (item.get("ShardCapacitySpecs") or [])
            if c.get("ShardCapacity") is not None and int(c.get("ShardCapacity")) >= 256
        )
        if not node_nums or not caps:
            continue

        if is_cluster:
            valid_shards = [s for s in shard_nums if s >= 2]
            if not valid_shards:
                continue
            sh = valid_shards[0]
            for nn in node_nums:
                for cap in caps:
                    if cap < 1024:
                        continue
                    score = (sh * nn * cap, nn, cap)
                    cand = {"shard_number": sh, "node_number": nn, "shard_capacity": cap}
                    if best_cls is None or score < best_cls[0]:
                        best_cls = (score, cand)
        else:
            for nn in node_nums:
                for cap in caps:
                    if nn == 1 and cap < 1024:
                        continue
                    # Prefer single-node (nn == 1) first: avoids ~40s master-replica sync
                    # during CI boot while staying ultra-cheap for 2-minute PostPaid runs.
                    score = (nn, nn * cap, cap)
                    cand = {"shard_number": 1, "node_number": nn, "shard_capacity": cap}
                    if best_std is None or score < best_std[0]:
                        best_std = (score, cand)

    std = best_std[1] if best_std else {"shard_number": 1, "node_number": 1, "shard_capacity": 1024}
    cls = best_cls[1] if best_cls else {"shard_number": 2, "node_number": 1, "shard_capacity": 1024}
    return {
        "std_node_number": std["node_number"],
        "std_shard_capacity": std["shard_capacity"],
        "cls_enabled": best_cls is not None or True,
        "cls_shard_number": cls["shard_number"],
        "cls_node_number": cls["node_number"],
        "cls_shard_capacity": cls["shard_capacity"],
    }


def resolve_highest_redis_version(
    ak: str,
    sk: str,
    region: str,
    caller: Callable[..., Dict[str, Any]] = call_volc_api,
) -> str:
    """Dynamically discover the highest available Redis Community Edition version."""
    versions: List[str] = []
    # DescribeParameterGroups lists all default system templates with their EngineVersion (5.0, 6.0, 7.0, ...)
    try:
        res = caller(
            ak, sk, "redis", region, "DescribeParameterGroups", {"PageNumber": 1, "PageSize": 100}
        )
        for pg in res.get("ParameterGroups") or []:
            v = str(pg.get("EngineVersion") or "").strip()
            if _parse_version_tuple(v) > (0,):
                versions.append(v)
    except Exception as exc:
        print(f"[volc-infra] DescribeParameterGroups fallback ({exc})", file=sys.stderr)

    if not versions:
        return "7.0"
    unique = sorted(set(versions), key=_parse_version_tuple, reverse=True)
    return unique[0]


def resolve_zone_and_bastion_type(
    ak: str,
    sk: str,
    region: str,
    preferred_zone: str = "",
    caller: Callable[..., Dict[str, Any]] = call_volc_api,
) -> Tuple[str, str]:
    """Pick a Redis-supported availability zone and an in-stock cheap 2C4G PostPaid ECS type."""
    redis_zones: List[str] = []
    try:
        res = caller(ak, sk, "redis", region, "DescribeZones", {"RegionId": region})
        for z in res.get("Zones") or []:
            zid = str(z.get("ZoneId") or "").strip()
            if zid:
                redis_zones.append(zid)
    except Exception as exc:
        print(f"[volc-infra] DescribeZones warning ({exc})", file=sys.stderr)

    ordered_zones: List[str] = []
    if preferred_zone and (not redis_zones or preferred_zone in redis_zones):
        ordered_zones.append(preferred_zone)
    for z in redis_zones:
        if z not in ordered_zones:
            ordered_zones.append(z)
    if not ordered_zones:
        ordered_zones = [preferred_zone or f"{region}-a"]

    # Query 2C4G ECS instance types once
    types_2c4g: set[str] = set()
    try:
        it_res = caller(ak, sk, "ecs", region, "DescribeInstanceTypes", {"MaxResults": 1000})
        for it in it_res.get("InstanceTypes") or []:
            cpu = int((it.get("Processor") or {}).get("Cpus") or 0)
            mem = int((it.get("Memory") or {}).get("Size") or 0)
            # Memory.Size is in MiB (4096) on Volcengine ECS API
            if cpu == 2 and mem in (4, 4096):
                tid = str(it.get("InstanceTypeId") or "").strip()
                if tid:
                    types_2c4g.add(tid)
    except Exception as exc:
        print(f"[volc-infra] DescribeInstanceTypes warning ({exc})", file=sys.stderr)

    # Probe each Redis zone for an in-stock PostPaid 2C4G ECS type
    for zid in ordered_zones:
        try:
            avail = caller(
                ak,
                sk,
                "ecs",
                region,
                "DescribeAvailableResource",
                {
                    "DestinationResource": "InstanceType",
                    "InstanceChargeType": "PostPaid",
                    "ZoneId": zid,
                },
            )
            in_stock: List[str] = []
            for az in avail.get("AvailableZones") or []:
                if str(az.get("Status") or "") != "Available":
                    continue
                for r in az.get("AvailableResources") or []:
                    for sr in r.get("SupportedResources") or []:
                        if str(sr.get("Status") or "") == "Available":
                            val = str(sr.get("Value") or "").strip()
                            if val and (not types_2c4g or val in types_2c4g):
                                in_stock.append(val)
            if in_stock:
                for pref in PREFERRED_ECS_FAMILIES:
                    if pref in in_stock:
                        return zid, pref
                # Pick smallest non-GPU general/compute large type
                clean = [t for t in sorted(in_stock) if ".large" in t and "gpu" not in t.lower()]
                return zid, (clean[0] if clean else sorted(in_stock)[0])
        except Exception as exc:
            print(f"[volc-infra] DescribeAvailableResource ({zid}) warning ({exc})", file=sys.stderr)

    return ordered_zones[0], "ecs.g3i.large"


def ensure_network(
    ak: str,
    sk: str,
    region: str,
    zone_id: str,
    caller: Callable[..., Dict[str, Any]] = call_volc_api,
) -> Dict[str, str]:
    """Find or create reusable shared free VPC & Subnet in (region, zone_id)."""
    # 1. VPC
    vpcs = caller(
        ak, sk, "vpc", region, "DescribeVpcs", {"VpcName": SHARED_VPC_NAME, "PageSize": 50}
    ).get("Vpcs") or []
    vpc = next((v for v in vpcs if v.get("VpcName") == SHARED_VPC_NAME), None)
    if vpc:
        vpc_id = vpc["VpcId"]
        vpc_cidr = vpc.get("CidrBlock") or SHARED_VPC_CIDR
        print(f"[volc-infra] Reusing VPC {vpc_id} ({SHARED_VPC_NAME}) in {region}", file=sys.stderr)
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
                "ProjectName": "default",
                "Description": "Shared free VPC for resp-compatibility CI",
            },
        )
        vpc_id = created["VpcId"]
        vpc_cidr = SHARED_VPC_CIDR
        print(f"[volc-infra] Created VPC {vpc_id} ({SHARED_VPC_NAME}), waiting...", file=sys.stderr)
        for _ in range(30):
            check = caller(ak, sk, "vpc", region, "DescribeVpcs", {"VpcIds": [vpc_id]}).get("Vpcs") or []
            if check and check[0].get("Status") == "Available":
                break
            time.sleep(2)

    # 2. Subnet in target zone
    sub_name = f"resp-compat-sub-{zone_id}"
    subs = caller(
        ak,
        sk,
        "vpc",
        region,
        "DescribeSubnets",
        {"VpcId": vpc_id, "ZoneId": zone_id, "PageSize": 50},
    ).get("Subnets") or []
    sub = next((s for s in subs if s.get("SubnetName") == sub_name), None) or (subs[0] if subs else None)
    if sub:
        subnet_id = sub["SubnetId"]
        print(f"[volc-infra] Reusing Subnet {subnet_id} in {zone_id}", file=sys.stderr)
    else:
        all_subs = caller(
            ak, sk, "vpc", region, "DescribeSubnets", {"VpcId": vpc_id, "PageSize": 100}
        ).get("Subnets") or []
        used = {s.get("CidrBlock", "") for s in all_subs}
        prefix = ".".join(vpc_cidr.split(".")[:2])
        octet = (ord(zone_id[-1]) % 100) + 10 if zone_id else 10
        cidr = f"{prefix}.{octet}.0/24"
        while cidr in used and octet < 250:
            octet += 1
            cidr = f"{prefix}.{octet}.0/24"
        created = caller(
            ak,
            sk,
            "vpc",
            region,
            "CreateSubnet",
            {
                "VpcId": vpc_id,
                "ZoneId": zone_id,
                "SubnetName": sub_name,
                "CidrBlock": cidr,
                "Description": "Shared free Subnet for resp-compatibility CI",
            },
        )
        subnet_id = created["SubnetId"]
        print(f"[volc-infra] Created Subnet {subnet_id} ({cidr}) in {zone_id}", file=sys.stderr)

    return {"vpc_id": vpc_id, "vpc_cidr": vpc_cidr, "subnet_id": subnet_id}


def _parse_volc_time(ts: str) -> Optional[datetime.datetime]:
    if not ts:
        return None
    s = ts.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return dt.astimezone(datetime.timezone.utc)
    except ValueError:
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
            if (t.get("Key") or "") == "run_id" and (t.get("Value") or "") == run_id:
                return True
    created = _parse_volc_time(created_str)
    if created is None:
        return False
    return (now - created).total_seconds() / 60.0 >= min_age_min


def cleanup_orphans(
    ak: str,
    sk: str,
    region: str,
    run_id: str = "",
    min_age_min: float = 30.0,
    caller: Callable[..., Dict[str, Any]] = call_volc_api,
    now: Optional[datetime.datetime] = None,
) -> Dict[str, int]:
    """Sweep any leaked Volcengine Redis, ECS bastion, EIP, KeyPair, SG, or AllowList."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    counts = {"redis": 0, "ecs": 0, "eip": 0, "keypair": 0, "sg": 0, "allowlist": 0}

    # 1. Leaked PostPaid Redis instances (resp-volc-*)
    try:
        res = caller(
            ak, sk, "redis", region, "DescribeDBInstances", {"RegionId": region, "PageNumber": 1, "PageSize": 100}
        )
        for inst in res.get("Instances") or []:
            iid = str(inst.get("InstanceId") or "")
            name = str(inst.get("InstanceName") or "")
            if not name.startswith(EPHEMERAL_REDIS_PREFIX):
                continue
            if inst.get("ChargeType") not in ("PostPaid", None):
                continue
            if inst.get("Status") in ("Deleting", "Deleted"):
                continue
            tags = inst.get("Tags") or []
            if not _is_stale_or_this_run(str(inst.get("CreateTime") or ""), tags, run_id, min_age_min, now):
                continue
            print(f"[volc-infra] Sweeping leaked Redis {iid} ({name})")
            try:
                caller(ak, sk, "redis", region, "DeleteDBInstance", {"InstanceId": iid})
                counts["redis"] += 1
            except Exception as exc:
                print(f"[volc-infra] DeleteDBInstance {iid} warning: {exc}")
    except Exception as exc:
        print(f"[volc-infra] DescribeDBInstances warning: {exc}")

    # 2. Leaked Bastion ECS instances (resp-compat-bastion-*)
    try:
        res = caller(ak, sk, "ecs", region, "DescribeInstances", {"MaxResults": 100})
        to_delete: List[str] = []
        for inst in res.get("Instances") or []:
            iid = str(inst.get("InstanceId") or "")
            name = str(inst.get("InstanceName") or "")
            if not name.startswith(EPHEMERAL_ECS_PREFIX):
                continue
            if inst.get("InstanceChargeType") != "PostPaid":
                continue
            tags = inst.get("Tags") or []
            if _is_stale_or_this_run(str(inst.get("CreatedAt") or ""), tags, run_id, min_age_min, now):
                to_delete.append(iid)
        if to_delete:
            print(f"[volc-infra] Deleting leaked Bastion ECS: {to_delete}")
            caller(ak, sk, "ecs", region, "DeleteInstances", {"InstanceIds": to_delete})
            counts["ecs"] = len(to_delete)
    except Exception as exc:
        print(f"[volc-infra] DescribeInstances (ecs) warning: {exc}")

    # 3. Leaked EIPs (resp-compat-eip-*)
    try:
        res = caller(ak, sk, "vpc", region, "DescribeEipAddresses", {"PageSize": 100})
        for eip in res.get("EipAddresses") or []:
            aid = str(eip.get("AllocationId") or "")
            name = str(eip.get("Name") or "")
            if not name.startswith(EPHEMERAL_EIP_PREFIX):
                continue
            if not _is_stale_or_this_run(str(eip.get("AllocationTime") or ""), None, "", min_age_min, now):
                if eip.get("Status") != "Available":
                    continue
            try:
                if eip.get("InstanceId"):
                    caller(ak, sk, "vpc", region, "DisassociateEipAddress", {"AllocationId": aid})
                    time.sleep(2)
                caller(ak, sk, "vpc", region, "ReleaseEipAddress", {"AllocationId": aid})
                counts["eip"] += 1
            except Exception as exc:
                print(f"[volc-infra] ReleaseEipAddress {aid} warning: {exc}")
    except Exception as exc:
        print(f"[volc-infra] DescribeEipAddresses warning: {exc}")

    # 4. Leaked KeyPairs (resp-compat-kp-*)
    try:
        res = caller(ak, sk, "ecs", region, "DescribeKeyPairs", {"MaxResults": 100})
        kps: List[str] = []
        for kp in res.get("KeyPairs") or []:
            name = str(kp.get("KeyPairName") or "")
            if not name.startswith(EPHEMERAL_KP_PREFIX):
                continue
            if _is_stale_or_this_run(str(kp.get("CreatedAt") or ""), None, "", min_age_min, now) or run_id:
                kps.append(name)
        if kps:
            print(f"[volc-infra] Sweeping leaked KeyPairs: {kps}")
            caller(ak, sk, "ecs", region, "DeleteKeyPairs", {"KeyPairNames": kps})
            counts["keypair"] = len(kps)
    except Exception as exc:
        print(f"[volc-infra] DescribeKeyPairs warning: {exc}")

    # 5. Leaked ephemeral SecurityGroups (resp-compat-sg-*)
    try:
        res = caller(ak, sk, "vpc", region, "DescribeSecurityGroups", {"PageSize": 100})
        for sg in res.get("SecurityGroups") or []:
            name = str(sg.get("SecurityGroupName") or "")
            if not name.startswith(EPHEMERAL_SG_PREFIX):
                continue
            if not _is_stale_or_this_run(str(sg.get("CreationTime") or ""), None, "", min_age_min, now):
                continue
            sg_id = sg["SecurityGroupId"]
            try:
                caller(ak, sk, "vpc", region, "DeleteSecurityGroup", {"SecurityGroupId": sg_id})
                counts["sg"] += 1
            except Exception as exc:
                print(f"[volc-infra] DeleteSecurityGroup {sg_id} warning: {exc}")
    except Exception as exc:
        print(f"[volc-infra] DescribeSecurityGroups warning: {exc}")

    # 6. Leaked Redis AllowLists (resp-compat-wl-*)
    try:
        res = caller(
            ak, sk, "redis", region, "DescribeAllowLists", {"RegionId": region}
        )
        for wl in res.get("AllowLists") or []:
            name = str(wl.get("AllowListName") or "")
            if not name.startswith(EPHEMERAL_WL_PREFIX):
                continue
            if int(wl.get("AssociatedInstanceNum") or 0) > 0:
                continue
            wid = wl["AllowListId"]
            try:
                caller(ak, sk, "redis", region, "DeleteAllowList", {"AllowListId": wid})
                counts["allowlist"] += 1
            except Exception as exc:
                print(f"[volc-infra] DeleteAllowList {wid} warning: {exc}")
    except Exception as exc:
        print(f"[volc-infra] DescribeAllowLists warning: {exc}")

    return counts


def teardown_fast(
    ak: str,
    sk: str,
    region: str,
    tfstate_path: str = "",
    run_id: str = "",
    caller: Callable[..., Dict[str, Any]] = call_volc_api,
) -> Dict[str, int]:
    """Fast parallel async teardown of Volcengine paid resources (Redis, ECS, EIP, KeyPair).

    Reads resource IDs directly from Terraform state (if present) and fires
    non-blocking deletes in parallel (~5s vs 35s synchronous `terraform destroy`),
    followed by `cleanup_orphans` to sweep any remaining ephemeral SGs/AllowLists.
    """
    redis_ids: List[str] = []
    ecs_ids: List[str] = []
    eip_ids: List[str] = []
    kp_names: List[str] = []
    sg_ids: List[str] = []
    wl_ids: List[str] = []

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
                    if rtype == "volcengine_redis_instance":
                        redis_ids.append(rid)
                    elif rtype == "volcengine_ecs_instance":
                        ecs_ids.append(rid)
                    elif rtype == "volcengine_eip_address":
                        eip_ids.append(rid)
                    elif rtype == "volcengine_ecs_key_pair":
                        kname = str(attrs.get("key_pair_name") or "")
                        if kname:
                            kp_names.append(kname)
                    elif rtype == "volcengine_security_group":
                        sg_ids.append(rid)
                    elif rtype == "volcengine_redis_allow_list":
                        wl_ids.append(rid)
        except Exception as exc:
            print(f"[volc-infra] Could not parse tfstate ({exc})", file=sys.stderr)

    counts = {"redis": 0, "ecs": 0, "eip": 0, "keypair": 0, "sg": 0, "allowlist": 0}

    def _del_redis(iid: str) -> int:
        try:
            caller(ak, sk, "redis", region, "DeleteDBInstance", {"InstanceId": iid})
            print(f"[volc-infra] Deleted Redis {iid}", file=sys.stderr)
            return 1
        except Exception as exc:
            print(f"[volc-infra] DeleteDBInstance {iid} warning: {exc}", file=sys.stderr)
            return 0

    def _del_ecs_and_eip() -> Tuple[int, int]:
        e_del, eip_del = 0, 0
        for aid in eip_ids:
            try:
                caller(ak, sk, "vpc", region, "DisassociateEipAddress", {"AllocationId": aid})
            except Exception:
                pass
        if ecs_ids:
            try:
                caller(ak, sk, "ecs", region, "DeleteInstances", {"InstanceIds": ecs_ids})
                e_del = len(ecs_ids)
                print(f"[volc-infra] Deleted Bastion ECS {ecs_ids}", file=sys.stderr)
            except Exception as exc:
                print(f"[volc-infra] DeleteInstances warning: {exc}", file=sys.stderr)
        if eip_ids:
            time.sleep(2)
            for aid in eip_ids:
                try:
                    caller(ak, sk, "vpc", region, "ReleaseEipAddress", {"AllocationId": aid})
                    eip_del += 1
                    print(f"[volc-infra] Released EIP {aid}", file=sys.stderr)
                except Exception as exc:
                    print(f"[volc-infra] ReleaseEipAddress {aid} warning: {exc}", file=sys.stderr)
        return e_del, eip_del

    with ThreadPoolExecutor(max_workers=6) as pool:
        r_futs = [pool.submit(_del_redis, iid) for iid in redis_ids]
        ecs_eip_fut = pool.submit(_del_ecs_and_eip)
        counts["redis"] = sum(f.result() for f in r_futs)
        counts["ecs"], counts["eip"] = ecs_eip_fut.result()

    if kp_names:
        try:
            caller(ak, sk, "ecs", region, "DeleteKeyPairs", {"KeyPairNames": kp_names})
            counts["keypair"] = len(kp_names)
        except Exception as exc:
            print(f"[volc-infra] DeleteKeyPairs warning: {exc}", file=sys.stderr)

    # Best-effort immediate cleanup of SG and AllowList (any still-detaching ones are swept by cleanup_orphans)
    for sg_id in sg_ids:
        try:
            caller(ak, sk, "vpc", region, "DeleteSecurityGroup", {"SecurityGroupId": sg_id})
            counts["sg"] += 1
        except Exception:
            pass
    for wl_id in wl_ids:
        try:
            caller(ak, sk, "redis", region, "DeleteAllowList", {"AllowListId": wl_id})
            counts["allowlist"] += 1
        except Exception:
            pass

    # Only run full-region orphan sweep if any tracked paid resource delete failed or tfstate missing
    all_paid_cleaned = (
        bool(redis_ids or ecs_ids)
        and counts["redis"] == len(redis_ids)
        and counts["ecs"] == len(ecs_ids)
        and counts["eip"] == len(eip_ids)
    )
    if not all_paid_cleaned:
        sweep = cleanup_orphans(ak, sk, region, run_id=run_id, caller=caller)
        for k in counts:
            counts[k] += sweep.get(k, 0)
    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description="Volcengine CI dynamic discovery, VPC reuse & cleanup")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_prep = sub.add_parser("prepare", help="Discover highest Redis version, cheapest specs, bastion type & shared VPC")
    p_prep.add_argument("--github-output", default="", help="Write outputs to GITHUB_OUTPUT")

    p_td = sub.add_parser("teardown-fast", help="Fast parallel async teardown from tfstate + orphan sweep")
    p_td.add_argument("--tfstate", default="terraform/volcengine/terraform.tfstate")
    p_td.add_argument("--run-id", default=os.environ.get("GITHUB_RUN_ID", ""))

    p_clean = sub.add_parser("cleanup-orphans", help="Sweep any leaked Volcengine resources")
    p_clean.add_argument("--run-id", default=os.environ.get("GITHUB_RUN_ID", ""))
    p_clean.add_argument("--min-age-min", type=float, default=30.0)

    args = parser.parse_args()
    ak = (
        os.environ.get("VOLC_ACCESS_KEY")
        or os.environ.get("VOLCENGINE_ACCESS_KEY")
        or os.environ.get("VOLC_ACCESS_KEY_ID")
        or ""
    )
    sk = (
        os.environ.get("VOLC_SECRET_KEY")
        or os.environ.get("VOLCENGINE_SECRET_KEY")
        or os.environ.get("VOLC_SECRET_ACCESS_KEY")
        or ""
    )
    region = os.environ.get("VOLC_REGION", "cn-beijing") or "cn-beijing"
    pref_zone = os.environ.get("VOLC_ZONE", "") or ""

    if not ak or not sk:
        print("[volc-infra] VOLC_ACCESS_KEY / VOLC_SECRET_KEY not set — skipping.", file=sys.stderr)
        return 0

    if args.cmd == "prepare":
        engine_version = resolve_highest_redis_version(ak, sk, region)
        specs_raw: List[Dict[str, Any]] = []
        try:
            specs_raw = (
                call_volc_api(ak, sk, "redis", region, "DescribeDBInstanceSpecs", {}).get("InstanceSpecs")
                or []
            )
        except Exception as exc:
            print(f"[volc-infra] DescribeDBInstanceSpecs fallback ({exc})", file=sys.stderr)
        spec_plan = select_cheapest_redis_specs(specs_raw)
        zone_id, bastion_type = resolve_zone_and_bastion_type(ak, sk, region, preferred_zone=pref_zone)
        net = ensure_network(ak, sk, region, zone_id)

        plan: Dict[str, Any] = {
            "region": region,
            "zone_id": zone_id,
            "bastion_instance_type": bastion_type,
            "engine_version": engine_version,
            **spec_plan,
            **net,
        }
        print(
            f"[volc-infra] Resolved plan in {region}/{zone_id}: "
            f"Redis {engine_version} Std(nodes={plan['std_node_number']}, cap={plan['std_shard_capacity']}MiB) "
            f"Cls(enabled={plan['cls_enabled']}, shards={plan['cls_shard_number']}, nodes={plan['cls_node_number']}, cap={plan['cls_shard_capacity']}MiB) "
            f"Bastion={bastion_type}",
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
        counts = teardown_fast(ak, sk, region, tfstate_path=args.tfstate, run_id=args.run_id)
        print(f"[volc-infra] Fast teardown summary ({region}): {json.dumps(counts)}")
        return 0

    if args.cmd == "cleanup-orphans":
        counts = cleanup_orphans(ak, sk, region, run_id=args.run_id, min_age_min=args.min_age_min)
        print(f"[volc-infra] Cleanup summary ({region}): {json.dumps(counts)}")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
