"""Unit tests for semantic version utilities and Redis/Valkey spec filtering."""

from resp_compat.version import (
    format_short_version,
    get_test_since,
    parse_version,
    test_applies,
    version_gt,
    version_le,
)


def test_parse_version_and_ordering():
    assert parse_version("8.10.0") > parse_version("8.2.0")
    assert parse_version("8.12.2-alpine") == (8, 12, 2)
    assert parse_version("9.2") == (9, 2, 0)
    assert version_le("7.2.0", "8.12.0")
    assert version_gt("8.10.0", "8.2.0")
    assert format_short_version("8.12.0") == "8.12"
    assert format_short_version("6.0.6") == "6.0.6"


def test_dual_spec_filtering():
    hexpire = {"name": "hexpire", "since": "7.4.0", "valkey_since": "9.0.0"}
    assert get_test_since(hexpire, "redis") == "7.4.0"
    assert get_test_since(hexpire, "valkey") == "9.0.0"

    assert test_applies(hexpire, spec="redis", specific_version="7.2.0") == (False, "version skipped")
    assert test_applies(hexpire, spec="redis", specific_version="7.4.0") == (True, None)
    assert test_applies(hexpire, spec="valkey", specific_version="8.1.0") == (False, "version skipped")
    assert test_applies(hexpire, spec="valkey", specific_version="9.0.0") == (True, None)

    valkey_only = {"name": "delifeq", "since": "9.0.0", "valkey_since": "9.0.0", "spec": "valkey"}
    assert test_applies(valkey_only, spec="redis", specific_version="8.12.0") == (False, "spec skipped")
    assert test_applies(valkey_only, spec="valkey", specific_version="9.0.0") == (True, None)

    redis_only = {"name": "digest", "since": "8.4.0", "spec": "redis"}
    assert test_applies(redis_only, spec="valkey", specific_version="9.2.0") == (False, "spec skipped")
    assert test_applies(redis_only, spec="redis", specific_version="8.4.0") == (True, None)


def test_cluster_tag_filtering():
    standalone_only = {"name": "move", "since": "1.0.0", "tags": "standalone"}
    cluster_only = {"name": "cluster myshardid", "since": "7.2.0", "tags": "cluster"}
    assert test_applies(standalone_only, cluster=False)[0] is True
    assert test_applies(standalone_only, cluster=True) == (False, "tags skipped")
    assert test_applies(cluster_only, cluster=False) == (False, "tags skipped")
    assert test_applies(cluster_only, cluster=True)[0] is True
