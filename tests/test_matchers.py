"""Unit tests for command parsing and flexible CTS result matchers."""

from resp_compat.matchers import (
    is_error_matcher,
    match_error,
    match_result,
    split_cmd_as_list,
    trans_cmd_to_binary,
)


def test_split_cmd_and_binary():
    assert split_cmd_as_list('echo "hello world"', False) == ["echo", "hello world"]
    assert split_cmd_as_list(r'vsetattr vs e1 "{\"cat\":\"tech\",\"n\":1}"', False) == [
        "vsetattr",
        "vs",
        "e1",
        '{"cat":"tech","n":1}',
    ]
    b = trans_cmd_to_binary(r'set k \x00\x01\n')
    parts = split_cmd_as_list(b, True)
    assert parts[0] == "set"
    assert parts[2] == b"\x00\x01\n"


def test_matchers_directives():
    assert match_result({"$regex": "^[0-9a-f]{16}$"}, "0123456789abcdef")[0]
    assert not match_result({"$regex": "^[0-9a-f]{16}$"}, "xyz")[0]
    assert match_result({"$range": [1, 60]}, 42)[0]
    assert not match_result({"$range": [1, 60]}, 0)[0]
    assert match_result({"$set": ["a", "b", "c"]}, ["c", "a", "b"])[0]
    assert match_result({"$kv": {"name": "c1", "inactive": {"$type": "int"}}}, ["name", "c1", "inactive", 5])[0]
    assert match_result({"$dict": {"proto": 3}}, {"proto": 3, "server": "redis"})[0]
    assert match_result({"$float": 1.5, "tol": 0.01}, 1.5001)[0]
    assert match_result(["OK", {"$range": [1, 10]}], ["OK", 5])[0]


def test_error_matcher():
    assert is_error_matcher({"$error": "WRONGTYPE"})
    assert match_error({"$error": "WRONGTYPE"}, RuntimeError("WRONGTYPE Operation against wrong key"))[0]
    assert not match_error({"$error": "WRONGTYPE"}, RuntimeError("syntax error"))[0]
