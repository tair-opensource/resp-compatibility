"""Semantic version utilities and Redis / Valkey version matrix definitions."""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

REDIS_ALL_VERSIONS: List[str] = [
    "1.0.0",
    "2.8.0",
    "3.2.0",
    "4.0.0",
    "5.0.0",
    "6.0.0",
    "6.2.0",
    "7.0.0",
    "7.2.0",
    "7.4.0",
    "8.0.0",
    "8.2.0",
    "8.4.0",
    "8.6.0",
    "8.8.0",
    "8.10.0",
    "8.12.0",
]

REDIS_REPORT_VERSIONS: List[str] = [
    "4.0.0",
    "5.0.0",
    "6.0.0",
    "6.2.0",
    "7.0.0",
    "7.2.0",
    "7.4.0",
    "8.0.0",
    "8.2.0",
    "8.4.0",
    "8.6.0",
    "8.8.0",
    "8.10.0",
    "8.12.0",
]

VALKEY_REPORT_VERSIONS: List[str] = [
    "7.2.0",
    "8.0.0",
    "8.1.0",
    "9.0.0",
    "9.1.0",
    "9.2.0",
]

SPEC_VERSIONS: Dict[str, List[str]] = {
    "redis": REDIS_REPORT_VERSIONS,
    "valkey": VALKEY_REPORT_VERSIONS,
}

# Commands disabled / restricted by default on managed cloud Redis/Valkey services
CLOUD_EXCLUDED_COMMANDS = frozenset({"acl", "client", "commandlog", "config", "lastsave", "slowlog", "waitaof"})
_NON_CLOUD_PROVIDERS = frozenset({"", "opensource", "local", "custom"})

_VERSION_RE = re.compile(r"(\d+)(?:\.(\d+))?(?:\.(\d+))?")


def is_cloud_provider(provider: Optional[str]) -> bool:
    """Return True when `provider` represents a managed cloud database service."""
    prov = (provider or "opensource").strip().lower()
    return prov not in _NON_CLOUD_PROVIDERS


def uses_cloud_excluded_command(test: dict) -> bool:
    """Return True if any command in `test` invokes a cloud-restricted admin/client command."""
    commands = test.get("command") or test.get("commands") or []
    for raw in commands:
        if not isinstance(raw, str):
            continue
        parts = raw.strip().split(None, 1)
        if parts and parts[0].lower() in CLOUD_EXCLUDED_COMMANDS:
            return True
    return False


def parse_version(version: str) -> Tuple[int, int, int]:
    """Parse a semantic version string into a (major, minor, patch) integer tuple."""
    if not version:
        return (0, 0, 0)
    match = _VERSION_RE.search(str(version).strip())
    if not match:
        raise ValueError(f"Invalid version string: {version!r}")
    major = int(match.group(1))
    minor = int(match.group(2) or 0)
    patch = int(match.group(3) or 0)
    return (major, minor, patch)


def version_le(a: str, b: str) -> bool:
    """Return True if version a <= version b."""
    return parse_version(a) <= parse_version(b)


def version_lt(a: str, b: str) -> bool:
    """Return True if version a < version b."""
    return parse_version(a) < parse_version(b)


def version_gt(a: str, b: str) -> bool:
    """Return True if version a > version b."""
    return parse_version(a) > parse_version(b)


def format_short_version(version: str) -> str:
    """Format '7.2.0' -> '7.2', '8.12.0' -> '8.12', '6.0.6' -> '6.0.6'."""
    major, minor, patch = parse_version(version)
    return f"{major}.{minor}" if patch == 0 else f"{major}.{minor}.{patch}"


def get_test_since(test: dict, spec: str = "redis") -> Optional[str]:
    """Return the version string when `test` was introduced for the given spec.

    Returns None if the test does not belong to `spec`.
    """
    test_spec = test.get("spec", "both")
    if spec == "redis":
        if test_spec == "valkey":
            return None
        return test.get("redis_since") or test.get("since")
    if spec == "valkey":
        if test_spec == "redis":
            return test.get("valkey_since")
        return test.get("valkey_since") or test.get("since")
    if spec == "all":
        return test.get("since") or test.get("valkey_since") or test.get("redis_since")
    raise ValueError(f"Unknown spec: {spec!r}. Expected 'redis', 'valkey', or 'all'.")


def test_applies(
    test: dict,
    *,
    cluster: bool = False,
    spec: str = "redis",
    specific_version: Optional[str] = None,
    provider: str = "opensource",
) -> Tuple[bool, Optional[str]]:
    """Determine if a test case should execute / be counted for the given parameters.

    Returns (applies, skip_reason).
    """
    if test.get("skipped"):
        return False, "skipped"

    tags = test.get("tags")
    if tags:
        if isinstance(tags, str):
            tag_set = {tags}
        else:
            tag_set = set(tags)
        if cluster and "standalone" in tag_set and "cluster" not in tag_set:
            return False, "tags skipped"
        if not cluster and "cluster" in tag_set and "standalone" not in tag_set:
            return False, "tags skipped"

    if is_cloud_provider(provider) and uses_cloud_excluded_command(test):
        return False, "cloud skipped"

    since = get_test_since(test, spec=spec)
    if since is None:
        return False, "spec skipped"

    if specific_version is not None:
        if version_gt(since, specific_version):
            return False, "version skipped"
        until_key = f"{spec}_until"
        until = test.get(until_key) or test.get("until")
        if until and version_gt(specific_version, until):
            return False, "version skipped"

    return True, None


test_applies.__test__ = False  # type: ignore[attr-defined]

