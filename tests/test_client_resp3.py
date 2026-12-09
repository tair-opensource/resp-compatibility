"""Unit tests for RespClientManager RESP3 fast-fail caching."""

from __future__ import annotations

import pytest
import redis

from resp_compat.client import RespClientManager


def test_resp3_response_error_fails_fast_and_caches():
    mgr = RespClientManager(host="127.0.0.1", port=6379, cluster_proxy=True, retries=3)
    calls = 0

    def fake_build(protocol=2):
        nonlocal calls
        calls += 1
        raise redis.exceptions.ResponseError("unknown command 'HELLO'")

    mgr._build_client = fake_build  # type: ignore[method-assign]

    with pytest.raises(ConnectionError, match="does not support RESP3"):
        mgr.connect(protocol=3)
    assert calls == 1

    # Subsequent calls must fail immediately from cache without opening another socket
    with pytest.raises(ConnectionError, match="cached"):
        mgr.connect(protocol=3)
    assert calls == 1


def test_safe_flush_falls_back_to_scan_delete_when_flush_disabled():
    mgr = RespClientManager(host="127.0.0.1", port=6379)
    deleted: list[str] = []
    flush_attempts = 0

    class RestrictedClient:
        def flushall(self):
            nonlocal flush_attempts
            flush_attempts += 1
            raise redis.exceptions.NoPermissionError("no permission to execute the command 'flushall'")

        def flushdb(self):
            nonlocal flush_attempts
            flush_attempts += 1
            raise redis.exceptions.NoPermissionError("no permission to execute the command 'flushdb'")

        def execute_command(self, *args):
            return "OK"

        def scan(self, cursor=0, count=500):
            return (0, ["k1", "k2"])

        def delete(self, *keys):
            deleted.extend(keys)
            return len(keys)

    mgr.client = RestrictedClient()
    mgr.safe_flush()
    assert mgr._flush_disabled is True
    assert deleted == ["k1", "k2"]
    assert flush_attempts == 2

    # Subsequent calls should skip flushall/flushdb completely and go straight to SCAN+DEL
    deleted.clear()
    mgr.safe_flush()
    assert deleted == ["k1", "k2"]
    assert flush_attempts == 2
