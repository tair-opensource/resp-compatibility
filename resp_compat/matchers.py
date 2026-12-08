"""Command parser and flexible result matchers for CTS test cases."""

from __future__ import annotations

import copy
import re
from typing import Any, List, Optional, Tuple, Union


def trans_cmd_to_binary(cmd: str) -> bytes:
    """Translate escape sequences in a command string into raw bytes."""
    array = bytearray()
    i = 0
    n = len(cmd)
    while i < n:
        if cmd[i] == "\\" and i + 1 < n:
            nxt = cmd[i + 1]
            if nxt == "\\":
                array.append(92)
                i += 2
            elif nxt == '"':
                array.append(34)
                i += 2
            elif nxt == "n":
                array.append(10)
                i += 2
            elif nxt == "r":
                array.append(13)
                i += 2
            elif nxt == "t":
                array.append(9)
                i += 2
            elif nxt == "a":
                array.append(7)
                i += 2
            elif nxt == "b":
                array.append(8)
                i += 2
            elif nxt == "x" and i + 3 < n:
                array.append(int(cmd[i + 2 : i + 4], 16))
                i += 4
            else:
                array.append(ord(cmd[i]))
                i += 1
        else:
            array.append(ord(cmd[i]))
            i += 1
    return bytes(array)


def split_cmd_as_list(
    cmd: Union[str, bytes], command_binary: bool = False
) -> List[Union[str, bytes]]:
    """Split a RESP command line respecting double quotes and escaped quotes."""
    parts: List[Union[str, bytes]] = []
    in_quote = False
    current_part: Union[str, bytes] = b"" if command_binary else ""
    i = 0
    n = len(cmd)
    while i < n:
        char = cmd[i]
        byte = char if command_binary else ord(char)
        if not command_binary and in_quote and char == "\\" and i + 1 < n and cmd[i + 1] == '"':
            current_part = current_part + '"'  # type: ignore[operator]
            i += 2
            continue
        if byte == ord('"'):
            in_quote = not in_quote
        elif byte == ord(" ") and not in_quote:
            parts.append(current_part)
            current_part = b"" if command_binary else ""
        else:
            if command_binary:
                current_part = current_part + bytes([byte])  # type: ignore[operator]
            else:
                current_part = current_part + char  # type: ignore[operator]
        i += 1
    parts.append(current_part)
    if command_binary and parts and isinstance(parts[0], bytes):
        parts[0] = parts[0].decode("utf-8")
    return parts


def sort_nested_list(value: Any) -> Any:
    """Return a recursively sorted copy of a list (non-mutating)."""
    if not isinstance(value, list):
        return value
    copied = [sort_nested_list(item) for item in value]
    has_nested = any(isinstance(item, (list, dict)) for item in copied)
    if has_nested:
        try:
            return sorted(copied, key=lambda x: str(x))
        except TypeError:
            return copied
    try:
        return sorted(copied)
    except TypeError:
        return sorted(copied, key=lambda x: str(x))


def _to_float(val: Any) -> Optional[float]:
    if isinstance(val, bool):
        return None
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, (str, bytes)):
        try:
            return float(val)
        except (ValueError, TypeError):
            return None
    return None


def compare_nested_lists_with_float_tolerance(
    expected: Any, actual: Any, tolerance: float = 0.01
) -> bool:
    """Compare nested structures where float-like strings/numbers match within tolerance."""
    if isinstance(expected, list) and isinstance(actual, list):
        if len(expected) != len(actual):
            return False
        return all(
            compare_nested_lists_with_float_tolerance(e, a, tolerance)
            for e, a in zip(expected, actual)
        )

    fe = _to_float(expected)
    fa = _to_float(actual)
    if fe is not None and fa is not None:
        return abs(fe - fa) < tolerance

    if type(expected) is not type(actual):
        return False
    return expected == actual


def _normalize_actual(val: Any) -> Any:
    """Normalize bytes/sets returned by redis-py (especially RESP3) for matching."""
    if isinstance(val, bytes):
        try:
            return val.decode("utf-8")
        except UnicodeDecodeError:
            return val
    if isinstance(val, set):
        return sorted([_normalize_actual(x) for x in val], key=lambda x: str(x))
    if isinstance(val, list):
        return [_normalize_actual(x) for x in val]
    if isinstance(val, dict):
        return {_normalize_actual(k): _normalize_actual(v) for k, v in val.items()}
    return val


def _to_kv_dict(actual: Any) -> Optional[dict]:
    """Convert a RESP2 flat key-value list or RESP3 dict into a Python dict."""
    if isinstance(actual, dict):
        return actual
    if isinstance(actual, list) and len(actual) % 2 == 0:
        out = {}
        for i in range(0, len(actual), 2):
            out[actual[i]] = actual[i + 1]
        return out
    return None


def is_error_matcher(expected: Any) -> bool:
    """Return True if the expected matcher expects the command to raise an error."""
    return isinstance(expected, dict) and "$error" in expected


def match_error(expected: dict, exc: Exception) -> Tuple[bool, Optional[str]]:
    """Check if an exception matches an {'$error': ...} expectation."""
    needle = expected.get("$error")
    msg = str(exc)
    if needle is True or needle == "":
        return True, None
    if isinstance(needle, str):
        if needle.lower() in msg.lower():
            return True, None
        return False, f"expected error containing {needle!r}, got: {msg!r}"
    if isinstance(needle, list):
        if any(str(n).lower() in msg.lower() for n in needle):
            return True, None
        return False, f"expected error containing one of {needle!r}, got: {msg!r}"
    return False, f"invalid $error matcher: {expected!r}"


def _match_directive(
    directive: dict, actual: Any, tolerance: float = 0.01
) -> Tuple[bool, Optional[str]]:
    if "$any" in directive:
        return True, None

    if "$not_null" in directive:
        if actual is not None:
            return True, None
        return False, "expected non-null value, got None"

    if "$type" in directive:
        expected_type = directive["$type"]
        type_map = {
            "int": lambda v: isinstance(v, int) and not isinstance(v, bool),
            "float": lambda v: isinstance(v, float),
            "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
            "str": lambda v: isinstance(v, str),
            "bytes": lambda v: isinstance(v, (bytes, str)),
            "list": lambda v: isinstance(v, list),
            "dict": lambda v: isinstance(v, dict),
            "bool": lambda v: isinstance(v, bool),
            "null": lambda v: v is None,
        }
        checker = type_map.get(expected_type)
        if checker is None:
            return False, f"unknown $type {expected_type!r}"
        if checker(actual):
            return True, None
        return False, f"expected type {expected_type}, got {type(actual).__name__} ({actual!r})"

    if "$regex" in directive:
        pattern = directive["$regex"]
        if not isinstance(actual, str):
            return False, f"expected str matching /{pattern}/, got {type(actual).__name__} ({actual!r})"
        if re.search(pattern, actual):
            return True, None
        return False, f"expected str matching /{pattern}/, got {actual!r}"

    if "$range" in directive:
        low, high = directive["$range"]
        num = _to_float(actual)
        if num is None:
            return False, f"expected number in [{low}, {high}], got {actual!r}"
        if low <= num <= high:
            return True, None
        return False, f"expected number in [{low}, {high}], got {actual!r}"

    if "$float" in directive:
        target = float(directive["$float"])
        tol = float(directive.get("tol", tolerance))
        num = _to_float(actual)
        if num is None:
            return False, f"expected float ~{target}, got {actual!r}"
        if abs(num - target) <= tol:
            return True, None
        return False, f"expected float ~{target} (tol={tol}), got {actual!r}"

    if "$contains" in directive:
        needle = directive["$contains"]
        try:
            if needle in actual:
                return True, None
        except TypeError:
            pass
        return False, f"expected {actual!r} to contain {needle!r}"

    if "$contains_all" in directive:
        needles = directive["$contains_all"]
        for needle in needles:
            try:
                if needle not in actual:
                    return False, f"expected {actual!r} to contain {needle!r}"
            except TypeError:
                return False, f"expected container containing {needles!r}, got {actual!r}"
        return True, None

    if "$in" in directive:
        candidates = directive["$in"]
        for cand in candidates:
            ok, _ = match_result(cand, actual, tolerance=tolerance)
            if ok:
                return True, None
        return False, f"expected one of {candidates!r}, got {actual!r}"

    if "$set" in directive:
        expected_items = directive["$set"]
        if not isinstance(actual, list):
            return False, f"expected list matching set {expected_items!r}, got {actual!r}"
        if sort_nested_list(expected_items) == sort_nested_list(actual):
            return True, None
        return False, f"expected unordered {expected_items!r}, got {actual!r}"

    if "$len" in directive:
        expected_len = directive["$len"]
        try:
            if len(actual) == expected_len:
                return True, None
            return False, f"expected len {expected_len}, got {len(actual)} ({actual!r})"
        except TypeError:
            return False, f"expected sized value of len {expected_len}, got {actual!r}"

    if "$min_len" in directive:
        min_len = directive["$min_len"]
        try:
            if len(actual) >= min_len:
                return True, None
            return False, f"expected len >= {min_len}, got {len(actual)} ({actual!r})"
        except TypeError:
            return False, f"expected sized value of len >= {min_len}, got {actual!r}"

    if "$kv" in directive:
        kv = _to_kv_dict(actual)
        if kv is None:
            return False, f"expected key-value mapping, got {actual!r}"
        for k, exp_v in directive["$kv"].items():
            if k not in kv:
                return False, f"missing key {k!r} in {kv!r}"
            ok, reason = match_result(exp_v, kv[k], tolerance=tolerance)
            if not ok:
                return False, f"key {k!r}: {reason}"
        return True, None

    if "$dict" in directive:
        if not isinstance(actual, dict):
            return False, f"expected dict, got {type(actual).__name__} ({actual!r})"
        expected_dict = directive["$dict"]
        if directive.get("$exact") and set(actual.keys()) != set(expected_dict.keys()):
            return False, f"expected exact keys {sorted(expected_dict.keys())}, got {sorted(actual.keys())}"
        for k, exp_v in expected_dict.items():
            if k not in actual:
                return False, f"missing key {k!r} in {actual!r}"
            ok, reason = match_result(exp_v, actual[k], tolerance=tolerance)
            if not ok:
                return False, f"key {k!r}: {reason}"
        return True, None

    # Regular plain dict comparison (e.g. RESP3 map)
    if not isinstance(actual, dict):
        return False, f"expected dict {directive!r}, got {actual!r}"
    if set(actual.keys()) != set(directive.keys()):
        return False, f"expected: {directive!r}, result: {actual!r}"
    for k, exp_v in directive.items():
        ok, reason = match_result(exp_v, actual[k], tolerance=tolerance)
        if not ok:
            return False, f"key {k!r}: {reason}"
    return True, None


def match_result(
    expected: Any,
    actual: Any,
    *,
    sort_result: bool = False,
    float_result: bool = False,
    tolerance: float = 0.01,
) -> Tuple[bool, Optional[str]]:
    """Compare expected CTS result against actual Redis/Valkey reply."""
    actual_norm = _normalize_actual(actual)
    expected_work = copy.deepcopy(expected)

    if isinstance(expected_work, dict):
        return _match_directive(expected_work, actual_norm, tolerance=tolerance)

    if sort_result and isinstance(expected_work, list) and isinstance(actual_norm, list):
        expected_work = sort_nested_list(expected_work)
        actual_norm = sort_nested_list(actual_norm)

    if float_result and isinstance(expected_work, list):
        if compare_nested_lists_with_float_tolerance(expected_work, actual_norm, tolerance=tolerance):
            return True, None
        return False, f"expected: {expected_work}, result: {actual_norm}"

    if isinstance(expected_work, list) and isinstance(actual_norm, list):
        if len(expected_work) != len(actual_norm):
            return False, f"expected: {expected_work}, result: {actual_norm}"
        for idx, (e_item, a_item) in enumerate(zip(expected_work, actual_norm)):
            ok, _ = match_result(e_item, a_item, sort_result=False, float_result=float_result, tolerance=tolerance)
            if not ok:
                return False, f"expected: {expected_work}, result: {actual_norm}"
        return True, None

    if expected_work == actual_norm and type(expected_work) is type(actual_norm):
        return True, None
    # Allow exact int/float equality when expected is numeric
    if expected_work == actual_norm and not isinstance(expected_work, bool) and not isinstance(actual_norm, bool):
        return True, None

    return False, f"expected: {expected_work}, result: {actual_norm}"
