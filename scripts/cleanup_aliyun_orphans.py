#!/usr/bin/env python3
"""Safety-net cleanup for any leaked resp-compatibility PostPaid Alibaba Cloud KVStore instances."""

from __future__ import annotations

import base64
import datetime
import hashlib
import hmac
import json
import os
import urllib.parse
import urllib.request
import uuid


def _percent_encode(val: str) -> str:
    return urllib.parse.quote(str(val), safe="-_.~")


def call_rkvstore_api(ak: str, sk: str, region: str, action: str, extra: dict) -> dict:
    params = {
        "Format": "JSON",
        "Version": "2015-01-01",
        "AccessKeyId": ak,
        "SignatureMethod": "HMAC-SHA1",
        "Timestamp": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "SignatureVersion": "1.0",
        "SignatureNonce": str(uuid.uuid4()),
        "Action": action,
        "RegionId": region,
    }
    params.update(extra)
    canonical = "&".join(f"{_percent_encode(k)}={_percent_encode(params[k])}" for k in sorted(params))
    string_to_sign = f"GET&%2F&{_percent_encode(canonical)}"
    sig = base64.b64encode(
        hmac.new((sk + "&").encode("utf-8"), string_to_sign.encode("utf-8"), hashlib.sha1).digest()
    ).decode("utf-8")
    params["Signature"] = sig
    url = "https://r-kvstore.aliyuncs.com/?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    ak = os.environ.get("ALI_ACCESS_KEY", "")
    sk = os.environ.get("ALI_SECRET_KEY", "")
    region = os.environ.get("ALI_REGION", "cn-hongkong") or "cn-hongkong"
    if not ak or not sk:
        return

    try:
        res = call_rkvstore_api(ak, sk, region, "DescribeInstances", {"PageSize": "100"})
    except Exception as exc:
        print(f"[cleanup-aliyun] DescribeInstances warning: {exc}")
        return

    instances = res.get("Instances", {}).get("KVStoreInstance", [])
    now = datetime.datetime.now(datetime.timezone.utc)
    for inst in instances:
        iid = inst.get("InstanceId", "")
        name = inst.get("InstanceName", "")
        charge = inst.get("ChargeType", "")
        status = inst.get("InstanceStatus", "")
        created_str = inst.get("CreateTime", "")
        if charge != "PostPaid":
            continue
        if not (name.startswith("resp-tair-") or name.startswith("resp-redis-")):
            continue
        if status not in ("Normal", "Inactive"):
            continue
        # Only sweep instances older than 20 minutes (so we never touch an active run)
        try:
            created = datetime.datetime.strptime(created_str, "%Y-%m-%dT%H:%M:%SZ").replace(
                tzinfo=datetime.timezone.utc
            )
            age_min = (now - created).total_seconds() / 60.0
        except Exception:
            age_min = 0
        if age_min < 20:
            continue
        print(f"[cleanup-aliyun] Deleting orphan PostPaid instance {iid} ({name}, age={age_min:.0f}m)")
        try:
            call_rkvstore_api(ak, sk, region, "DeleteInstance", {"InstanceId": iid})
        except Exception as exc:
            print(f"[cleanup-aliyun] DeleteInstance {iid} warning: {exc}")


if __name__ == "__main__":
    main()
