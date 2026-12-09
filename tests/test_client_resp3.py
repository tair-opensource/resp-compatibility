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
