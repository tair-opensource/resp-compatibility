"""Unit tests for semantic version utilities and Redis/Valkey spec filtering."""

import io
import json
import os

from resp_compat.runner import run_suite
from resp_compat.version import (
    CLOUD_EXCLUDED_COMMANDS,
    format_short_version,
    get_test_since,
    is_cloud_provider,
    parse_version,
    test_applies,
    uses_cloud_excluded_command,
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


def test_cloud_provider_skips_restricted_admin_commands():
    assert CLOUD_EXCLUDED_COMMANDS == frozenset({"acl", "client", "commandlog", "config", "lastsave", "slowlog", "waitaof"})
    assert is_cloud_provider("opensource") is False
    assert is_cloud_provider("local") is False
    for prov in ("aliyun", "tencent", "volcengine", "aws", "azure", "gcp", "huawei"):
        assert is_cloud_provider(prov) is True

    restricted_cases = [
        {"name": "acl whoami", "since": "6.0.0", "command": ["acl whoami"], "result": ["default"]},
        {"name": "client list", "since": "2.8.0", "command": ["CLIENT LIST"], "result": ["$str"]},
        {"name": "commandlog len", "since": "8.1.0", "command": ["COMMANDLOG LEN slow"], "result": ["$int"]},
        {"name": "config get", "since": "2.0.0", "command": ["CONFIG GET maxmemory"], "result": ["$list"]},
        {"name": "lastsave", "since": "1.0.0", "command": ["lastsave"], "result": ["$int"]},
        {"name": "slowlog len", "since": "2.8.0", "command": ["slowlog len", "slowlog reset"], "result": ["$int", "OK"]},
        {"name": "waitaof command", "since": "7.2.0", "command": ["waitaof 0 0 10"], "result": [[0, 0]]},
    ]
    normal_cases = [
        {"name": "set command", "since": "1.0.0", "command": ["set k v"], "result": ["OK"]},
        {"name": "command list FILTERBY ACLCAT string", "since": "7.0.0", "command": ["command list FILTERBY ACLCAT string"], "result": ["$list"]},
    ]

    for tc in restricted_cases:
        assert uses_cloud_excluded_command(tc) is True
        assert test_applies(tc, provider="opensource") == (True, None)
        for prov in ("aliyun", "tencent", "volcengine", "aws", "azure", "gcp", "huawei"):
            assert test_applies(tc, provider=prov) == (False, "cloud skipped")

    for tc in normal_cases:
        assert uses_cloud_excluded_command(tc) is False
        assert test_applies(tc, provider="aliyun") == (True, None)

    # Verify against real cts.json
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(repo_root, "cts.json"), "r", encoding="utf-8") as f:
        cts_tests = json.load(f)
    cloud_skipped = [t for t in cts_tests if uses_cloud_excluded_command(t)]
    assert len(cloud_skipped) == 42
    for t in cloud_skipped:
        first_cmds = {c.strip().split()[0].lower() for c in t["command"] if c.strip()}
        assert first_cmds & CLOUD_EXCLUDED_COMMANDS


def test_run_suite_does_not_execute_restricted_commands_on_cloud():
    executed_cmds = []

    class FakeClient:
        def execute_command(self, *args):
            executed_cmds.append(args)
            if args[0].lower() == "set":
                return b"OK"
            if args[0].lower() == "acl":
                return b"default"
            return b"OK"

    class FakeMgr:
        cluster = False
        use_cluster_client = False

        def probe_server_info(self):
            return {"detected_version": "7.0.15"}

        def safe_flush(self, flush_all=False):
            pass

        def get_client(self, protocol=2):
            return FakeClient()

        def reset_connection(self, protocol=2):
            pass

    tests = [
        {"name": "set key", "category": "string", "since": "1.0.0", "command": ["set k v"], "result": ["OK"]},
        {"name": "acl whoami", "category": "server", "since": "6.0.0", "command": ["acl whoami"], "result": ["default"]},
        {"name": "client id", "category": "connection", "since": "5.0.0", "command": ["client id"], "result": ["OK"]},
        {"name": "commandlog len", "category": "server", "since": "8.1.0", "command": ["commandlog len slow"], "result": ["OK"]},
        {"name": "config resetstat", "category": "server", "since": "2.0.0", "command": ["config resetstat"], "result": ["OK"]},
        {"name": "lastsave", "category": "server", "since": "1.0.0", "command": ["lastsave"], "result": ["OK"]},
        {"name": "slowlog len", "category": "server", "since": "2.8.0", "command": ["slowlog len"], "result": ["OK"]},
        {"name": "waitaof command", "category": "generic", "since": "7.2.0", "command": ["waitaof 0 0 10"], "result": ["OK"]},
    ]

    # Cloud run: only `set k v` executes; the 7 restricted cases are skipped and excluded from totals
    cloud_rep = run_suite(FakeMgr(), tests, product="AliyunRedis", provider="aliyun", spec="all", logfile=io.StringIO())
    assert executed_cmds == [("set", "k", "v")]
    assert cloud_rep.summary["overall"]["total"] == 1
    assert cloud_rep.summary["overall"]["passed"] == 1
    assert cloud_rep.summary["overall"]["skipped"] == 7
    skipped_reasons = {c.name: c.reason for c in cloud_rep.cases if c.status == "skipped"}
    assert skipped_reasons == {
        "acl whoami": "cloud skipped",
        "client id": "cloud skipped",
        "commandlog len": "cloud skipped",
        "config resetstat": "cloud skipped",
        "lastsave": "cloud skipped",
        "slowlog len": "cloud skipped",
        "waitaof command": "cloud skipped",
    }

    # Open-source run: all 8 cases execute
    executed_cmds.clear()
    oss_rep = run_suite(FakeMgr(), tests, product="Valkey", provider="opensource", spec="all", logfile=io.StringIO())
    assert len(executed_cmds) == 8
    assert oss_rep.summary["overall"]["total"] == 8
    assert oss_rep.summary["overall"]["skipped"] == 0
