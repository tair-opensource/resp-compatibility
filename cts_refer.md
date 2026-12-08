# CTS Supported Commands & Version Matrix

> This document is auto-generated from `cts.json` via `python3 scripts/generate_cts_refer.py`.
> It covers both **Redis (1.0 – 8.12)** and **Valkey (7.2 – 9.2)** specifications, plus **RESP3** protocol checks.

- **Total active test cases**: 512
- **Categories**: 19
- **Redis target versions**: 4.0, 5.0, 6.0, 6.2, 7.0, 7.2, 7.4, 8.0, 8.2, 8.4, 8.6, 8.8, 8.10, 8.12
- **Valkey target versions**: 7.2, 8.0, 8.1, 9.0, 9.1, 9.2

## Coverage Summary by Category

| Category | Total Cases | Standalone-only | Cluster-only | Dual-mode | Redis Spec | Valkey Spec |
|---|---:|---:|---:|---:|---:|---:|
| **array** | 3 | 0 | 0 | 3 | 3 | 0 |
| **bitmap** | 17 | 5 | 2 | 10 | 16 | 11 |
| **cluster** | 3 | 0 | 3 | 0 | 2 | 3 |
| **connection** | 8 | 8 | 0 | 0 | 7 | 8 |
| **generic** | 44 | 10 | 3 | 31 | 43 | 44 |
| **geo** | 48 | 7 | 7 | 34 | 47 | 48 |
| **hash** | 34 | 0 | 0 | 34 | 34 | 34 |
| **hyperloglog** | 4 | 1 | 1 | 2 | 4 | 4 |
| **list** | 53 | 15 | 14 | 24 | 53 | 50 |
| **pathhash** | 2 | 0 | 0 | 2 | 0 | 2 |
| **pubsub** | 15 | 6 | 0 | 9 | 15 | 15 |
| **resp3** | 6 | 1 | 0 | 5 | 6 | 6 |
| **scripting** | 20 | 20 | 0 | 0 | 19 | 20 |
| **server** | 13 | 13 | 0 | 0 | 11 | 12 |
| **set** | 40 | 11 | 11 | 18 | 39 | 33 |
| **sorted_set** | 102 | 26 | 23 | 53 | 100 | 97 |
| **stream** | 32 | 0 | 0 | 32 | 32 | 26 |
| **string** | 60 | 10 | 10 | 40 | 59 | 57 |
| **transaction** | 8 | 8 | 0 | 0 | 8 | 8 |

## Detailed Command Test Cases

### Array (3 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `arinsert and arring commands` | both | redis | 8.8.0 | — | RESP2 |
| `armset armget argetrange ardel commands` | both | redis | 8.8.0 | — | RESP2 |
| `arset arget arlen arcount commands` | both | redis | 8.8.0 | — | RESP2 |

### Bitmap (17 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `getbit command` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `setbit command` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `bitcount command` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `bitop command` | cluster | both | 2.6.0 | 2.6.0 | RESP2 |
| `bitop command` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `bitpos command` | both | both | 2.8.7 | 2.8.7 | RESP2 |
| `bitfield command` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `bitfield_ro command` | both | both | 6.0.0 | 6.0.0 | RESP2 |
| `bitcount with BYTE / BIT` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `bitpos with BYTE / BIT` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `bitcount with optional end` | both | valkey | — | 8.0.0 | RESP2 |
| `bitop ANDOR command` | standalone | redis | 8.2.0 | — | RESP2 |
| `bitop DIFF command` | cluster | redis | 8.2.0 | — | RESP2 |
| `bitop DIFF command` | standalone | redis | 8.2.0 | — | RESP2 |
| `bitop DIFF1 command` | standalone | redis | 8.2.0 | — | RESP2 |
| `bitop ONE command` | standalone | redis | 8.2.0 | — | RESP2 |
| `bitrangeintarray command` | both | redis | 8.12.0 | — | RESP2 |

### Cluster (3 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `cluster myshardid command` | cluster | both | 7.2.0 | 7.2.0 | RESP2 |
| `cluster slot-stats command` | cluster | both | 8.2.0 | 8.0.0 | RESP2 |
| `clusterscan command` | cluster | valkey | — | 9.1.0 | RESP2 |

### Connection (8 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `echo command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `ping command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `client setname and getname` | standalone | both | 2.6.9 | 2.6.9 | RESP2 |
| `client id command` | standalone | both | 5.0.0 | 5.0.0 | RESP2 |
| `hello 2 handshake` | standalone | both | 6.0.0 | 6.0.0 | RESP2 |
| `client no-touch on and off` | standalone | both | 7.2.0 | 7.2.0 | RESP2 |
| `client setinfo lib-name and lib-ver` | standalone | both | 7.2.0 | 7.2.0 | RESP2 |
| `client capa command` | standalone | valkey | — | 8.0.0 | RESP2 |

### Generic (44 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `del command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `exists command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `expire command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `keys command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `move command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `pttl command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `randomkey command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `rename command` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `rename command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `renamenx command` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `renamenx command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `sort command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `ttl command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `type command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `wrongtype error semantics` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `expireat command` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `persist command` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `object encoding command` | both | both | 2.2.3 | 2.2.3 | RESP2 |
| `dump command` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `pexpire command` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `pexpireat command` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `restore command` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `scan command` | standalone | both | 2.8.0 | 2.8.0 | RESP2 |
| `restore with REPLACE` | both | both | 3.0.0 | 3.0.0 | RESP2 |
| `touch command` | both | both | 3.2.1 | 3.2.1 | RESP2 |
| `unlink command` | both | both | 4.0.0 | 4.0.0 | RESP2 |
| `restore with ABSTTL` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `restore with IDLETIME` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `scan with TYPE` | standalone | both | 6.0.0 | 6.0.0 | RESP2 |
| `copy command` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `copy command` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `expire with GT / LT` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `expire with NX / XX` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `expireat with GT / LT` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `expireat with NX / XX` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `expiretime command` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `pexpire with GT / LT` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `pexpire with NX / XX` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `pexpireat with GT / LT` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `pexpireat with NX / XX` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `pexpiretime command` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `sort_ro command` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `waitaof command` | standalone | both | 7.2.0 | 7.2.0 | RESP2 |
| `move with REPLACE option` | standalone | valkey | — | 9.2.0 | RESP2 |

### Geo (48 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `geoadd command` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `geodist command` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `geodist with M / KM / FT / MI` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `geohash command` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `geopos command` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `georadius command` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `georadius with ASC / DESC` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `georadius with COUNT` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `georadius with STORE / STOREDIST` | cluster | both | 3.2.0 | 3.2.0 | RESP2 |
| `georadius with STORE / STOREDIST` | standalone | both | 3.2.0 | 3.2.0 | RESP2 |
| `georadius with WITHCOORD / WITHDIST / WITHHASH` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `georadius_ro command` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `georadius_ro with ASC / DESC` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `georadius_ro with COUNT` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `georadius_ro with WITHCOORD / WITHDIST / WITHHASH` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `georadiusbymember command` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `georadiusbymember with ASC / DESC` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `georadiusbymember with COUNT` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `georadiusbymember with STORE / STOREDIST` | cluster | both | 3.2.0 | 3.2.0 | RESP2 |
| `georadiusbymember with STORE / STOREDIST` | standalone | both | 3.2.0 | 3.2.0 | RESP2 |
| `georadiusbymember with WITHCOORD / WITHDIST / WITHHASH` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `georadiusbymember_ro command` | both | both | 3.2.10 | 3.2.10 | RESP2 |
| `georadiusbymember_ro with ASC / DESC` | both | both | 3.2.10 | 3.2.10 | RESP2 |
| `georadiusbymember_ro with COUNT` | both | both | 3.2.10 | 3.2.10 | RESP2 |
| `georadiusbymember_ro with WITHCOORD / WITHDIST / WITHHASH` | both | both | 3.2.10 | 3.2.10 | RESP2 |
| `geoadd with CH / NX / XX` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `georadius with ANY option for COUNT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `georadius_ro with ANY option for COUNT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `georadiusbymember with ANY option for COUNT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `georadiusbymember_ro with ANY option for COUNT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearch command` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearch with ASC / DESC` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearch with COUNT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearch with WITHCOORD / WITHDIST / WITHHASH` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearchstore command` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearchstore command` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearchstore with ASC / DESC` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearchstore with ASC / DESC` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearchstore with COUNT` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearchstore with COUNT` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearchstore with STOREDIST` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearchstore with STOREDIST` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `georadius with support for uppercase unit names` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `georadiusbymember with support for uppercase unit names` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `geosearch with support for uppercase unit names` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `geosearchstore with support for uppercase unit names` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `geosearchstore with support for uppercase unit names` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `geosearch with BYPOLYGON` | both | valkey | — | 9.0.0 | RESP2 |

### Hash (34 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `hdel command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hexists command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hget command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hgetall command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hincrby command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hkeys command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hlen command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hmget command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hmset command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hset command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hsetnx command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hvals command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hdel with multiple field` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `hincrbyfloat command` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `hscan command` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `hscan with MATCH and COUNT` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `hstrlen command` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `hset command with multiple field and value` | both | both | 4.0.0 | 4.0.0 | RESP2 |
| `hrandfield command` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `hrandfield with COUNT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `hrandfield with WITHVALUES` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `hexpire basic and missing fields` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpire immediate deletion with 0` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpire with GT and LT` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpire with NX and XX` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpireat and hexpiretime commands` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hpersist command` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hpexpire and hpttl commands` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hpexpireat and hpexpiretime commands` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hgetdel command` | both | both | 8.0.0 | 9.1.0 | RESP2 |
| `hgetex with EX and PERSIST` | both | both | 8.0.0 | 9.0.0 | RESP2 |
| `hsetex basic with EX` | both | both | 8.0.0 | 9.0.0 | RESP2 |
| `hsetex with FNX and FXX` | both | both | 8.0.0 | 9.0.0 | RESP2 |
| `hsetex with PX and KEEPTTL` | both | both | 8.0.0 | 9.0.0 | RESP2 |

### Hyperloglog (4 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `pfadd command` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `pfcount command` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `pfmerge command` | cluster | both | 2.8.9 | 2.8.9 | RESP2 |
| `pfmerge command` | standalone | both | 2.8.9 | 2.8.9 | RESP2 |

### List (53 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `lindex command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `llen command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lpop command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lpush command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lrange command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lrem command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lset command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `ltrim command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `rpop command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `rpush command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `rpoplpush command` | cluster | both | 1.2.0 | 1.2.0 | RESP2 |
| `rpoplpush command` | standalone | both | 1.2.0 | 1.2.0 | RESP2 |
| `blpop command` | cluster | both | 2.0.0 | 2.0.0 | RESP2 |
| `blpop command` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `brpop command` | cluster | both | 2.0.0 | 2.0.0 | RESP2 |
| `brpop command` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `brpoplpush command` | cluster | both | 2.2.0 | 2.2.0 | RESP2 |
| `brpoplpush command` | standalone | both | 2.2.0 | 2.2.0 | RESP2 |
| `linsert command` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `lpushx command` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `rpushx command` | cluster | both | 2.2.0 | 2.2.0 | RESP2 |
| `rpushx command` | standalone | both | 2.2.0 | 2.2.0 | RESP2 |
| `lpush with multiple element` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `rpush with multiple element` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `lpushx with multiple element` | both | both | 4.0.0 | 4.0.0 | RESP2 |
| `rpushx with multiple element` | cluster | both | 4.0.0 | 4.0.0 | RESP2 |
| `rpushx with multiple element` | standalone | both | 4.0.0 | 4.0.0 | RESP2 |
| `blpop with double timeout` | cluster | both | 6.0.0 | 6.0.0 | RESP2 |
| `blpop with double timeout` | standalone | both | 6.0.0 | 6.0.0 | RESP2 |
| `brpop with double timeout` | cluster | both | 6.0.0 | 6.0.0 | RESP2 |
| `brpop with double timeout` | standalone | both | 6.0.0 | 6.0.0 | RESP2 |
| `brpoplpush with double timeout` | cluster | both | 6.0.0 | 6.0.0 | RESP2 |
| `brpoplpush with double timeout` | standalone | both | 6.0.0 | 6.0.0 | RESP2 |
| `lpos command` | both | both | 6.0.6 | 6.0.6 | RESP2 |
| `lpos with COUNT` | both | both | 6.0.6 | 6.0.6 | RESP2 |
| `lpos with MAXLEN` | both | both | 6.0.6 | 6.0.6 | RESP2 |
| `lpos with RANK` | both | both | 6.0.6 | 6.0.6 | RESP2 |
| `lpos with RANK, COUNT and MAXLEN` | both | both | 6.0.6 | 6.0.6 | RESP2 |
| `blmove command` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `blmove command` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `lmove command` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `lmove command` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `lpop with COUNT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `rpop with COUNT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `blmpop command` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `blmpop with COUNT` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `blmpop with COUNT` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `lmpop command` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `lmpop with COUNT` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `lmpop with COUNT` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `blmovem command` | standalone | redis | 8.10.0 | — | RESP2 |
| `lmovem command` | cluster | redis | 8.10.0 | — | RESP2 |
| `lmovem command` | standalone | redis | 8.10.0 | — | RESP2 |

### Pathhash (2 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `phpathexists phpathcount phprefixes phdel phpathdel` | both | valkey | — | 9.2.0 | RESP2 |
| `phset phget phgetall commands` | both | valkey | — | 9.2.0 | RESP2 |

### Pubsub (15 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `psubscribe command` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `publish command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `punsubscribe command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `subscribe command` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `unsubscribe command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `pubsub channels command` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `pubsub numpat command` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `pubsub numsub command` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `psubscribe with RESET` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `subscribe with RESET` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `pubsub shardchannels command` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `pubsub shardnumsub command` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `spublish command` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `ssubscribe command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `sunsubscribe command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |

### Resp3 (6 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `resp3 get missing key returns null` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 hello 3 handshake` | standalone | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 hgetall returns map` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 smembers returns set` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 zrange withscores returns nested pairs` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 zscore returns double` | both | both | 6.0.0 | 6.0.0 | RESP3 |

### Scripting (20 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `eval command` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `evalsha command` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `script exists command` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `script flush command` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `script load command` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `script flush with ASYNC` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `script flush with SYNC` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `eval_ro command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `evalsha_ro command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `fcall command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `fcall_ro command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `function delete command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `function flush command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `function flush with ASYNC` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `function flush with SYNC` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `function list command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `function load command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `function restore command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `function stats command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `script show command` | standalone | valkey | — | 8.0.0 | RESP2 |

### Server (13 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `dbsize command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `flushall command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `flushdb command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `time command` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `command count` | standalone | both | 2.8.13 | 2.8.13 | RESP2 |
| `flushall with async` | standalone | both | 4.0.0 | 4.0.0 | RESP2 |
| `flushdb with async` | standalone | both | 4.0.0 | 4.0.0 | RESP2 |
| `swapdb command` | standalone | both | 4.0.0 | 4.0.0 | RESP2 |
| `flushall with sync` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `flushdb with sync` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `commandlog len and reset` | standalone | valkey | — | 8.1.0 | RESP2 |
| `hotkeys start get stop reset` | standalone | redis | 8.6.0 | — | RESP2 |
| `acl setrole getrole roles delrole` | standalone | valkey | — | 9.2.0 | RESP2 |

### Set (40 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `sadd command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `scard command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `sdiff command` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `sdiff command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `sdiffstore command` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `sdiffstore command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `sinter command` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `sinter command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `sinterstore command` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `sinterstore command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `sismember command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `smembers command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `smove command` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `smove command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `spop command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `srandmember command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `srem command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `sunion command` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `sunion command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `sunionstore command` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `sunionstore command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `sadd with multiple members` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `srem with multiple member` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `srandmember with COUNT` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `sscan command` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `sscan with MATCH and COUNT` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `spop with COUNT` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `smismember command` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `sintercard command` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `sintercard command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `sintercard with LIMIT` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `sintercard with LIMIT` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `sdiffcard command` | cluster | redis | 8.10.0 | — | RESP2 |
| `sdiffcard command` | standalone | redis | 8.10.0 | — | RESP2 |
| `sunioncard command` | cluster | redis | 8.10.0 | — | RESP2 |
| `sunioncard command` | standalone | redis | 8.10.0 | — | RESP2 |
| `sexpire and sttl commands` | both | redis | 8.12.0 | — | RESP2 |
| `sexpireat and sexpiretime commands` | both | redis | 8.12.0 | — | RESP2 |
| `spexpire spttl and spersist commands` | both | redis | 8.12.0 | — | RESP2 |
| `sismember with XX option` | both | valkey | — | 9.2.0 | RESP2 |

### Sorted Set (102 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `zrangebyscore command` | both | both | 1.0.5 | 1.0.5 | RESP2 |
| `zrangebyscore with LIMIT` | both | both | 1.0.5 | 1.0.5 | RESP2 |
| `zadd command` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zcard command` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zincrby command` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zrange command` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zrange with WITHSCORES` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zrem command` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zremrangebyscore command` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zrevrange command` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zrevrange with WITHSCORES` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zscore command` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zcount command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `zinterstore command` | cluster | both | 2.0.0 | 2.0.0 | RESP2 |
| `zinterstore command` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `zinterstore with AGGREGATE` | cluster | both | 2.0.0 | 2.0.0 | RESP2 |
| `zinterstore with AGGREGATE` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `zinterstore with WEIGHTS` | cluster | both | 2.0.0 | 2.0.0 | RESP2 |
| `zinterstore with WEIGHTS` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `zrangebyscore with WITHSCORES` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `zrank command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `zremrangebyrank command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `zrevrank command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `zunionstore command` | cluster | both | 2.0.0 | 2.0.0 | RESP2 |
| `zunionstore command` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `zunionstore with WEIGHTS and AGGREGATE` | cluster | both | 2.0.0 | 2.0.0 | RESP2 |
| `zunionstore with WEIGHTS and AGGREGATE` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `zrevrangebyscore command` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `zrevrangebyscore with LIMIT` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `zrevrangebyscore with WITHSCORES` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `zadd with multiple elements` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `zrem with multiple elements` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `zscan command` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `zscan with MATCH and COUNT` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `zlexcount command` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `zrangebylex command` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `zrangebylex with LIMIT` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `zremrangebylex command` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `zrevrangebylex command` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `zrevrangebylex with LIMIT` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `zadd with XX / NX / CH / INCR` | both | both | 3.0.2 | 3.0.2 | RESP2 |
| `bzpopmax command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `bzpopmin command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `zpopmax command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `zpopmax with COUNT` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `zpopmin command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `zpopmin with COUNT` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `bzpopmax with double timeout` | both | both | 6.0.0 | 6.0.0 | RESP2 |
| `bzpopmin with double timeout` | both | both | 6.0.0 | 6.0.0 | RESP2 |
| `zadd with GT / LT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zdiff command` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zdiff command` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zdiffstore command` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zdiffstore command` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zinter WITHSCORES` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zinter WITHSCORES` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zinter command` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zinter command` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zinter with AGGREGATE` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zinter with AGGREGATE` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zinter with WEIGHTS` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zinter with WEIGHTS` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zmscore command` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrandmember command` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrandmember with COUNT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrandmember with WITHSCORES` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrange with BYSCORE / BYLEX` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrange with LIMIT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrange with REV` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrangestore command` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrangestore command` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrangestore with BYSCORE / BYLEX` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrangestore with BYSCORE / BYLEX` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrangestore with LIMIT` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrangestore with LIMIT` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrangestore with REV` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrangestore with REV` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zunion command` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zunion command` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zunion with WEIGHTS and AGGREGATE` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zunion with WEIGHTS and AGGREGATE` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zunion with WITHSCORES` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zunion with WITHSCORES` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `bzmpop command` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `bzmpop command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `bzmpop with COUNT` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `bzmpop with COUNT` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `zintercard command` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `zintercard command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `zintercard with LIMIT` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `zintercard with LIMIT` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `zmpop command` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `zmpop with COUNT` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `zrank with WITHSCORE` | both | both | 7.2.0 | 7.2.0 | RESP2 |
| `zrevrank with WITHSCORE` | both | both | 7.2.0 | 7.2.0 | RESP2 |
| `zscan with NOSCORES option` | both | valkey | — | 8.0.0 | RESP2 |
| `zinter with AGGREGATE COUNT` | standalone | redis | 8.8.0 | — | RESP2 |
| `zunion with AGGREGATE COUNT` | standalone | redis | 8.8.0 | — | RESP2 |
| `zmove command` | cluster | redis | 8.12.0 | — | RESP2 |
| `zmove command` | standalone | redis | 8.12.0 | — | RESP2 |
| `zmovemember command` | standalone | redis | 8.12.0 | — | RESP2 |
| `zrange with XX option` | both | valkey | — | 9.2.0 | RESP2 |

### Stream (32 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `xack command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xadd command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xclaim command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xdel command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xgroup create command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xgroup create with MKSTREAM` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xgroup delconsumer command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xgroup destroy command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xgroup setid command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xlen command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xpending command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xrange command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xread command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xreadgroup command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xrevrange command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xtrim command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xadd with NOMKSTREAM/MINID/LIMIT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `xgroup createconsumer command` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `xrevrange command with EXCLUSIVE RANGES` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `xtrim command with MINID/LIMIT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `xadd with EXPLICIT ID` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `xgroup create with ENTRIESREAD` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `xgroup setid with ENTRIESREAD` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `xinfo consumers inactive field` | both | both | 7.2.0 | 7.2.0 | RESP2 |
| `xackdel with DELREF and ACKED` | both | both | 8.2.0 | 9.2.0 | RESP2 |
| `xadd with KEEPREF and DELREF trim` | both | redis | 8.2.0 | — | RESP2 |
| `xdelex with KEEPREF and DELREF` | both | both | 8.2.0 | 9.2.0 | RESP2 |
| `xtrim with DELREF` | both | redis | 8.2.0 | — | RESP2 |
| `xreadgroup with CLAIM option` | both | redis | 8.4.0 | — | RESP2 |
| `xadd with IDMP idempotency` | both | redis | 8.6.0 | — | RESP2 |
| `xadd with IDMPAUTO idempotency` | both | redis | 8.6.0 | — | RESP2 |
| `xcfgset command` | both | redis | 8.6.0 | — | RESP2 |

### String (60 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `decr command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `decrby command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `get command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `getset command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `incr command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `incr non-integer error semantics` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `incrby command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `mget command` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `mget command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `set and get command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `set command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `setnx command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `substr command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `mset command` | cluster | both | 1.0.1 | 1.0.1 | RESP2 |
| `mset command` | standalone | both | 1.0.1 | 1.0.1 | RESP2 |
| `msetnx command` | cluster | both | 1.0.1 | 1.0.1 | RESP2 |
| `msetnx command` | standalone | both | 1.0.1 | 1.0.1 | RESP2 |
| `append command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `setex command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `setrange command` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `strlen command` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `getrange command` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `incrbyfloat command` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `psetex command` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `set with EX / PX` | both | both | 2.6.12 | 2.6.12 | RESP2 |
| `set with NX / XX` | both | both | 2.6.12 | 2.6.12 | RESP2 |
| `set with KEEPTTL` | both | both | 6.0.0 | 6.0.0 | RESP2 |
| `getdel command` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `getex command` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `getex with EX` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `getex with EXAT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `getex with PERSIST` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `getex with PX` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `getex with PXAT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `set with EXAT / PXAT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `set with GET` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `lcs command` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `lcs command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `lcs with IDX` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `lcs with IDX` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `lcs with LEN` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `lcs with LEN` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `lcs with MINMATCHLEN` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `lcs with MINMATCHLEN` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `lcs with WITHMATCHLEN` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `lcs with WITHMATCHLEN` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `set with NX and GET` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `delex with IFDEQ and IFDNE` | both | redis | 8.4.0 | — | RESP2 |
| `delex with IFEQ and IFNE` | both | both | 8.4.0 | 9.2.0 | RESP2 |
| `digest command` | both | redis | 8.4.0 | — | RESP2 |
| `msetex basic with EX` | cluster | both | 8.4.0 | 9.1.0 | RESP2 |
| `msetex basic with EX` | standalone | both | 8.4.0 | 9.1.0 | RESP2 |
| `msetex with NX and XX` | cluster | both | 8.4.0 | 9.1.0 | RESP2 |
| `msetex with NX and XX` | standalone | both | 8.4.0 | 9.1.0 | RESP2 |
| `set with IFDNE condition` | both | redis | 8.4.0 | — | RESP2 |
| `set with IFEQ condition` | both | both | 8.4.0 | 8.1.0 | RESP2 |
| `set with IFNE condition` | both | both | 8.4.0 | 9.2.0 | RESP2 |
| `increx basic with EX and BYINT` | both | both | 8.8.0 | 9.2.0 | RESP2 |
| `increx with LBOUND UBOUND and SATURATE` | both | both | 8.8.0 | 9.2.0 | RESP2 |
| `delifeq command` | both | valkey | — | 9.0.0 | RESP2 |

### Transaction (8 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `exec command` | standalone | both | 1.2.0 | 1.2.0 | RESP2 |
| `multi command` | standalone | both | 1.2.0 | 1.2.0 | RESP2 |
| `multi exec transaction` | standalone | both | 1.2.0 | 1.2.0 | RESP2 |
| `discard command` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `multi discard transaction` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `unwatch command` | standalone | both | 2.2.0 | 2.2.0 | RESP2 |
| `watch command` | standalone | both | 2.2.0 | 2.2.0 | RESP2 |
| `watch unwatch transaction` | standalone | both | 2.2.0 | 2.2.0 | RESP2 |

