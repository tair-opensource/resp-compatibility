"""Redis/Valkey connection management, server info auto-detection, and safe cleanup."""

from __future__ import annotations

import time
from typing import Any, Dict, Optional

import redis
from redis.cluster import RedisCluster


class RespClientManager:
    """Manages standalone, cluster, and RESP3 connections with retry & server probing."""

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 6379,
        password: Optional[str] = None,
        username: Optional[str] = None,
        ssl: bool = False,
        cluster: bool = False,
        cluster_proxy: bool = False,
        socket_timeout: float = 10.0,
        socket_connect_timeout: float = 10.0,
        retries: int = 3,
    ) -> None:
        self.host = host
        self.port = int(port)
        self.password = password or None
        self.username = username or None
        self.ssl = bool(ssl)
        # cluster=True means cluster test rules apply; cluster_proxy=True connects via single proxy endpoint
        self.cluster = bool(cluster or cluster_proxy)
        self.cluster_proxy = bool(cluster_proxy)
        self.use_cluster_client = bool(cluster and not cluster_proxy)
        self.socket_timeout = socket_timeout
        self.socket_connect_timeout = min(socket_connect_timeout, socket_timeout)
        self.retries = retries
        self.client: Any = None
        self.resp3_client: Any = None
        self._resp3_unsupported_error: Optional[str] = None
        self._flush_disabled: bool = False

    def connect(self, protocol: int = 2) -> Any:
        if protocol == 3 and self._resp3_unsupported_error is not None:
            raise ConnectionError(
                f"Server {self.host}:{self.port} does not support RESP3 (cached): {self._resp3_unsupported_error}"
            )

        last_err: Optional[Exception] = None
        for attempt in range(1, self.retries + 1):
            try:
                client = self._build_client(protocol=protocol)
                if not client.ping():
                    raise RuntimeError("PING did not return truthy response")
                if protocol == 2:
                    self.client = client
                else:
                    self.resp3_client = client
                return client
            except redis.exceptions.ResponseError as exc:
                # Server explicitly rejected HELLO 3 (e.g., unknown command / NOPROTO);
                # do not retry or sleep across all subsequent RESP3 test cases.
                if protocol == 3:
                    self._resp3_unsupported_error = str(exc)
                    raise ConnectionError(
                        f"Server {self.host}:{self.port} does not support RESP3: {exc}"
                    ) from exc
                last_err = exc
                if attempt < self.retries:
                    time.sleep(min(2 * attempt, 5))
            except (redis.exceptions.TimeoutError, TimeoutError) as exc:
                # Fail fast on socket timeouts during reconnect/RESP3 handshake to avoid
                # multiplying socket_timeout across long backoff loops (e.g. Kvrocks/PikiwiDB).
                if protocol == 3 and self.client is not None:
                    self._resp3_unsupported_error = f"RESP3 handshake timeout: {exc}"
                    raise ConnectionError(
                        f"Server {self.host}:{self.port} does not support RESP3: {exc}"
                    ) from exc
                last_err = exc
                if attempt < min(self.retries, 2):
                    time.sleep(0.3)
                    continue
                break
            except Exception as exc:
                if protocol == 3 and self.client is not None:
                    self._resp3_unsupported_error = str(exc)
                    raise ConnectionError(
                        f"Server {self.host}:{self.port} does not support RESP3: {exc}"
                    ) from exc
                last_err = exc
                if attempt < self.retries:
                    time.sleep(min(attempt, 3))
        raise ConnectionError(
            f"Failed to connect to {self.host}:{self.port} (cluster={self.cluster}, protocol={protocol}): {last_err}"
        ) from last_err

    def _build_client(self, protocol: int = 2) -> Any:
        common_kwargs: Dict[str, Any] = {
            "host": self.host,
            "port": self.port,
            "password": self.password,
            "username": self.username,
            "ssl": self.ssl,
            "decode_responses": True,
            "protocol": protocol,
            "socket_timeout": self.socket_timeout,
            "socket_connect_timeout": self.socket_connect_timeout,
        }
        if self.ssl:
            common_kwargs["ssl_cert_reqs"] = None

        if self.use_cluster_client:
            client = RedisCluster(**common_kwargs)
            self._clear_cluster_callbacks(client)
            return client
        else:
            client = redis.Redis(**common_kwargs)
            client.response_callbacks = {}
            return client

    @staticmethod
    def _clear_cluster_callbacks(client: RedisCluster) -> None:
        client.response_callbacks = {}
        try:
            for _, nodes in dict(client.nodes_manager.slots_cache).items():
                for node in nodes:
                    if getattr(node, "redis_connection", None) is not None:
                        node.redis_connection.response_callbacks = {}
        except Exception:
            pass
        try:
            for node in client.get_nodes():
                if getattr(node, "redis_connection", None) is not None:
                    node.redis_connection.response_callbacks = {}
        except Exception:
            pass

    def get_client(self, protocol: int = 2) -> Any:
        if protocol == 3:
            if self.resp3_client is None:
                return self.connect(protocol=3)
            return self.resp3_client
        if self.client is None:
            return self.connect(protocol=2)
        return self.client

    def reset_connection(self, protocol: int = 2) -> Any:
        """Close and recreate connection (needed after QUIT, SUBSCRIBE, RESET, etc.)."""
        if protocol == 3 and self.resp3_client is not None:
            try:
                self.resp3_client.close()
            except Exception:
                pass
            self.resp3_client = None
        elif protocol == 2 and self.client is not None:
            try:
                self.client.close()
            except Exception:
                pass
            self.client = None
        return self.connect(protocol=protocol)

    def _scan_and_delete(self, client: Any) -> None:
        """Fallback DB wipe via SCAN + DEL/UNLINK when FLUSHALL/FLUSHDB are disabled by ACL."""
        if not self.cluster:
            try:
                client.execute_command("SELECT", 0)
            except Exception:
                pass
        cursor: Any = 0
        seen_cursors = 0
        while seen_cursors < 1000:
            seen_cursors += 1
            cursor, keys = client.scan(cursor=cursor, count=500)
            if keys:
                try:
                    client.delete(*keys)
                except redis.exceptions.ResponseError:
                    # Cluster/proxy CROSSSLOT fallback: delete keys individually
                    for k in keys:
                        try:
                            client.delete(k)
                        except Exception:
                            pass
            if cursor in (0, b"0", "0"):
                break

    def safe_flush(self, flush_all: bool = False) -> None:
        """Clear database state between tests, handling cluster & restricted cloud servers.

        Uses `FLUSHDB` by default (faster on proxy clusters & multi-DB servers) and
        `FLUSHALL` only when requested after multi-DB commands (`SELECT`/`MOVE`/`SWAPDB`),
        falling back to `SCAN + DEL` when flush commands are disabled by server ACLs.
        """
        client = self.get_client(protocol=2)
        if self._flush_disabled:
            try:
                self._scan_and_delete(client)
                return
            except Exception:
                client = self.reset_connection(protocol=2)
                try:
                    self._scan_and_delete(client)
                except Exception:
                    pass
                return

        first = client.flushall if flush_all else client.flushdb
        second = client.flushdb if flush_all else client.flushall

        flush_perm_err = False
        try:
            first()
            return
        except redis.exceptions.ResponseError:
            flush_perm_err = True
        except Exception:
            pass
        try:
            second()
            return
        except redis.exceptions.ResponseError:
            if flush_perm_err:
                self._flush_disabled = True
                try:
                    self._scan_and_delete(client)
                    return
                except Exception:
                    pass
        except Exception:
            pass
        # Reconnect once if previous command (e.g. QUIT/SUBSCRIBE) left connection closed/subscribed
        client = self.reset_connection(protocol=2)
        first = client.flushall if flush_all else client.flushdb
        second = client.flushdb if flush_all else client.flushall
        try:
            first()
        except redis.exceptions.ResponseError:
            try:
                second()
            except redis.exceptions.ResponseError:
                self._flush_disabled = True
                try:
                    self._scan_and_delete(client)
                except Exception:
                    pass
            except Exception:
                pass
        except Exception:
            try:
                second()
            except Exception:
                pass

    def probe_server_info(self) -> Dict[str, Any]:
        """Auto-detect server engine, version, and deployment mode via INFO server."""
        info: Dict[str, Any] = {
            "host": self.host,
            "port": self.port,
            "cluster": self.cluster,
            "ssl": self.ssl,
            "server_name": None,
            "detected_version": None,
            "redis_version": None,
            "valkey_version": None,
            "os": None,
        }
        try:
            # Use a fresh temporary client with default callbacks to parse INFO cleanly
            raw = self.get_client(protocol=2).execute_command("INFO", "server")
            if isinstance(raw, dict):
                # Cluster mode may return {node: info_str}
                raw = next(iter(raw.values()), "")
            if isinstance(raw, bytes):
                raw = raw.decode("utf-8", errors="replace")
            if isinstance(raw, str):
                kv: Dict[str, str] = {}
                for line in raw.splitlines():
                    line = line.strip()
                    if not line or line.startswith("#") or ":" not in line:
                        continue
                    k, v = line.split(":", 1)
                    kv[k.strip()] = v.strip()
                info["redis_version"] = kv.get("redis_version")
                info["valkey_version"] = kv.get("valkey_version")
                info["server_name"] = kv.get("server_name")
                info["os"] = kv.get("os")
                if kv.get("valkey_version"):
                    info["detected_version"] = kv["valkey_version"]
                    info["server_name"] = info["server_name"] or "valkey"
                elif kv.get("dragonfly_version"):
                    info["detected_version"] = kv["dragonfly_version"]
                    info["server_name"] = "dragonfly"
                elif kv.get("garnet_version"):
                    info["detected_version"] = kv["garnet_version"]
                    info["server_name"] = "garnet"
                elif kv.get("kvrocks_version"):
                    info["detected_version"] = kv["kvrocks_version"]
                    info["server_name"] = "kvrocks"
                elif kv.get("pikiwidb_version"):
                    info["detected_version"] = kv["pikiwidb_version"]
                    info["server_name"] = "pikiwidb"
                    # PikiwiDB implements FLUSHDB/FLUSHALL by deleting and reopening
                    # the entire RocksDB directory; rapid per-test flushes crash it.
                    self._flush_disabled = True
                elif kv.get("pika_version"):
                    info["detected_version"] = kv["pika_version"]
                    info["server_name"] = "pikiwidb"
                    self._flush_disabled = True
                elif kv.get("redis_version"):
                    info["detected_version"] = kv["redis_version"]
                    info["server_name"] = info["server_name"] or "redis"
        except Exception:
            pass
        return info

    def close(self) -> None:
        for c in (self.client, self.resp3_client):
            if c is not None:
                try:
                    c.close()
                except Exception:
                    pass
        self.client = None
        self.resp3_client = None
