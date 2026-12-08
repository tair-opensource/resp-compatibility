# CTS Supported Commands & Version Matrix

> This document is auto-generated from `cts.json` via `python3 scripts/generate_cts_refer.py`.
> It covers both **Redis (1.0 – 8.12)** and **Valkey (7.2 – 9.2)** specifications, plus **RESP3** protocol checks.

- **Total active test cases**: 1775
- **Categories**: 20
- **Redis target versions**: 4.0, 5.0, 6.0, 6.2, 7.0, 7.2, 7.4, 8.0, 8.2, 8.4, 8.6, 8.8, 8.10, 8.12
- **Valkey target versions**: 7.2, 8.0, 8.1, 9.0, 9.1, 9.2

## Coverage Summary by Category

| Category | Total Cases | Standalone-only | Cluster-only | Dual-mode | Redis Spec | Valkey Spec |
|---|---:|---:|---:|---:|---:|---:|
| **array** | 57 | 2 | 1 | 54 | 57 | 0 |
| **bitmap** | 77 | 16 | 8 | 53 | 75 | 58 |
| **cluster** | 27 | 0 | 27 | 0 | 25 | 25 |
| **connection** | 21 | 21 | 0 | 0 | 15 | 21 |
| **generic** | 122 | 43 | 13 | 66 | 121 | 113 |
| **geo** | 78 | 11 | 9 | 58 | 74 | 78 |
| **hash** | 153 | 6 | 1 | 146 | 152 | 141 |
| **hyperloglog** | 20 | 5 | 6 | 9 | 20 | 20 |
| **list** | 154 | 40 | 29 | 85 | 154 | 139 |
| **pathhash** | 51 | 1 | 2 | 48 | 0 | 51 |
| **pubsub** | 22 | 6 | 0 | 16 | 22 | 22 |
| **resp3** | 64 | 8 | 0 | 56 | 60 | 56 |
| **scripting** | 42 | 36 | 1 | 5 | 41 | 42 |
| **server** | 47 | 46 | 0 | 1 | 36 | 44 |
| **set** | 131 | 38 | 25 | 68 | 128 | 99 |
| **sorted_set** | 250 | 65 | 41 | 144 | 242 | 226 |
| **stream** | 129 | 3 | 3 | 123 | 129 | 108 |
| **string** | 267 | 30 | 26 | 211 | 263 | 238 |
| **transaction** | 22 | 22 | 0 | 0 | 16 | 22 |
| **vector_set** | 41 | 2 | 1 | 38 | 41 | 0 |

## Detailed Command Test Cases

### Array (57 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `ardel last element auto-deletes key` | both | redis | 8.8.0 | — | RESP2 |
| `ardel missing index returns 0` | both | redis | 8.8.0 | — | RESP2 |
| `ardel multiple indices shrinks arcount and recalculates arlen` | both | redis | 8.8.0 | — | RESP2 |
| `ardelrange deletes range of elements` | both | redis | 8.8.0 | — | RESP2 |
| `ardelrange full array auto-deletes key` | both | redis | 8.8.0 | — | RESP2 |
| `ardelrange multiple disjoint ranges in single call` | both | redis | 8.8.0 | — | RESP2 |
| `ardelrange on missing key returns 0` | both | redis | 8.8.0 | — | RESP2 |
| `arget on missing key and out-of-bounds index returns nil` | both | redis | 8.8.0 | — | RESP2 |
| `argetrange on missing key returns positional nils` | both | redis | 8.8.0 | — | RESP2 |
| `argetrange start greater than end traverses in reverse` | both | redis | 8.8.0 | — | RESP2 |
| `argetrange with sparse holes returns nils in gaps` | both | redis | 8.8.0 | — | RESP2 |
| `argrep EXACT with and without NOCASE` | both | redis | 8.8.0 | — | RESP2 |
| `argrep GLOB pattern with dash-plus bounds` | both | redis | 8.8.0 | — | RESP2 |
| `argrep MATCH substring search with NOCASE` | both | redis | 8.8.0 | — | RESP2 |
| `argrep RE regular expression with WITHVALUES` | both | redis | 8.8.0 | — | RESP2 |
| `argrep glob match with WITHVALUES` | both | redis | 8.8.0 | — | RESP2 |
| `argrep multiple predicates with AND and OR` | both | redis | 8.8.0 | — | RESP2 |
| `argrep on sparse array and missing key` | both | redis | 8.8.0 | — | RESP2 |
| `arinfo default and FULL metadata on sparse array` | both | redis | 8.8.0 | — | RESP2 |
| `arinfo returns array metadata` | both | redis | 8.8.0 | — | RESP2 |
| `arinsert advances arnext and returns last inserted index` | both | redis | 8.8.0 | — | RESP2 |
| `arinsert and arring commands` | both | redis | 8.8.0 | — | RESP2 |
| `arlastitems after arring wrap returns chronological order` | both | redis | 8.8.0 | — | RESP2 |
| `arlastitems basic REV and count larger than length` | both | redis | 8.8.0 | — | RESP2 |
| `arlastitems returns most recently inserted elements` | both | redis | 8.8.0 | — | RESP2 |
| `armget on missing key returns list of nils` | both | redis | 8.8.0 | — | RESP2 |
| `armset armget argetrange ardel commands` | both | redis | 8.8.0 | — | RESP2 |
| `armset mixed sparse indices and overwrites` | both | redis | 8.8.0 | — | RESP2 |
| `armset odd arguments returns error` | both | redis | 8.8.0 | — | RESP2 |
| `arnext and arseek cursor control` | both | redis | 8.8.0 | — | RESP2 |
| `arop MATCH counts exact matching values in range` | both | redis | 8.8.0 | — | RESP2 |
| `arop SUM MIN MAX AVG on numeric array` | both | redis | 8.8.0 | — | RESP2 |
| `arop SUM MIN MAX on float array` | both | redis | 8.8.0 | — | RESP2 |
| `arop SUM MIN MAX on integer array` | both | redis | 8.8.0 | — | RESP2 |
| `arop USED counts non-empty elements in subrange` | both | redis | 8.8.0 | — | RESP2 |
| `arop bitwise AND OR XOR on integer array` | both | redis | 8.8.0 | — | RESP2 |
| `arop on missing key and invalid negative index` | both | redis | 8.8.0 | — | RESP2 |
| `array COPY RENAME DUMP RESTORE lifecycle` | standalone | redis | 8.8.0 | — | RESP2 |
| `array COPY and RENAME cluster` | cluster | redis | 8.8.0 | — | RESP2 |
| `array arity errors across commands` | standalone | redis | 8.8.0 | — | RESP2 |
| `array sparse-to-dense encoding preserves all elements` | both | redis | 8.8.0 | — | RESP2 |
| `array ttl preserved across arset arinsert and ardel` | both | redis | 8.8.0 | — | RESP2 |
| `array wrongtype errors` | both | redis | 8.8.0 | — | RESP2 |
| `arring circular buffer wraps around and overwrites oldest slots` | both | redis | 8.8.0 | — | RESP2 |
| `arring shrinking ring size preserves newest elements` | both | redis | 8.8.0 | — | RESP2 |
| `arring single item larger batch than ring size` | both | redis | 8.8.0 | — | RESP2 |
| `arscan full range subrange and LIMIT pagination` | both | redis | 8.8.0 | — | RESP2 |
| `arscan iterates non-empty indices` | both | redis | 8.8.0 | — | RESP2 |
| `arseek on missing key creates cursor or errors gracefully` | both | redis | 8.8.0 | — | RESP2 |
| `arseek rewinds and jumps arinsert cursor` | both | redis | 8.8.0 | — | RESP2 |
| `arset arget arlen arcount commands` | both | redis | 8.8.0 | — | RESP2 |
| `arset binary value with null bytes` | both | redis | 8.8.0 | — | RESP2 |
| `arset empty string and UTF-8 values` | both | redis | 8.8.0 | — | RESP2 |
| `arset multiple contiguous values starting at non-zero index` | both | redis | 8.8.0 | — | RESP2 |
| `arset negative index returns error` | both | redis | 8.8.0 | — | RESP2 |
| `arset overwrite existing index does not increase arcount` | both | redis | 8.8.0 | — | RESP2 |
| `arset sparse indices arlen vs arcount` | both | redis | 8.8.0 | — | RESP2 |

### Bitmap (77 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `arity error setbit missing value` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `bitmap setbit on empty string creates 1 byte` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `getbit command` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `getbit on missing key returns 0` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `setbit and getbit basic toggling` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `setbit command` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `setbit high offset auto-expands string` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `setbit invalid bit value error` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `setbit negative offset error` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `bitcount command` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `bitcount missing key returns 0` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `bitmap bitop XOR key with itself cluster` | cluster | both | 2.6.0 | 2.6.0 | RESP2 |
| `bitmap bitop XOR key with itself zeroes all bits` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `bitmap wrongtype errors` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `bitop 3-key AND OR XOR` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `bitop 3-key AND OR XOR cluster` | cluster | both | 2.6.0 | 2.6.0 | RESP2 |
| `bitop AND OR XOR NOT different lengths` | cluster | both | 2.6.0 | 2.6.0 | RESP2 |
| `bitop AND OR XOR NOT different lengths` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `bitop NOT multiple sources rejected error` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `bitop NOT on missing key deletes dest` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `bitop command` | cluster | both | 2.6.0 | 2.6.0 | RESP2 |
| `bitop command` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `bitop invalid operation error` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `ttl preserved after setbit` | both | both | 2.6.12 | 2.6.12 | RESP2 |
| `bitpos all ones returns -1 when bounded` | both | both | 2.8.7 | 2.8.7 | RESP2 |
| `bitpos all ones returns first bit past end when unbounded` | both | both | 2.8.7 | 2.8.7 | RESP2 |
| `bitpos command` | both | both | 2.8.7 | 2.8.7 | RESP2 |
| `bitpos find 1 and 0 on missing and populated keys` | both | both | 2.8.7 | 2.8.7 | RESP2 |
| `bitpos find 1 on all-zeros returns -1` | both | both | 2.8.7 | 2.8.7 | RESP2 |
| `bitpos negative byte indices` | both | both | 2.8.7 | 2.8.7 | RESP2 |
| `setbit every bit position 0 through 7 forms 0xff` | both | both | 2.8.7 | 2.8.7 | RESP2 |
| `bitfield OVERFLOW FAIL rejects signed overflow` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `bitfield OVERFLOW SAT clamps negative underflow` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `bitfield OVERFLOW WRAP SAT FAIL` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `bitfield command` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `bitfield hash-multiplier offset #` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `bitfield i5 signed wrap positive to negative` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `bitfield signed and unsigned GET SET INCRBY` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `bitfield u1 single-bit toggle and wrap` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `bitfield u16 i16 u32 i32 u63 i64 widths` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `bitfield u63 max 63-bit unsigned integer` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `bitmap bitfield i2 signed min and max` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `ttl preserved after bitfield SET` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `bitfield_ro command` | both | both | 6.0.0 | 6.0.0 | RESP2 |
| `bitfield_ro missing key returns 0` | both | both | 6.0.0 | 6.0.0 | RESP2 |
| `bitfield_ro multi-offset GET` | both | both | 6.0.0 | 6.0.0 | RESP2 |
| `bitfield_ro reads without modifying` | both | both | 6.0.0 | 6.0.0 | RESP2 |
| `bitfield_ro rejects write subcommand` | both | both | 6.0.0 | 6.0.0 | RESP2 |
| `bitcount BIT range` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `bitcount BYTE negative indices` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `bitcount full vs explicit 0 -1 BYTE` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `bitcount start > end returns 0` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `bitcount with BYTE / BIT` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `bitmap bitcount single byte negative index` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `bitpos with BIT unit` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `bitpos with BYTE / BIT` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `bitcount optional end negative index (valkey)` | both | valkey | — | 8.0.0 | RESP2 |
| `bitcount with optional end` | both | valkey | — | 8.0.0 | RESP2 |
| `bitop ANDOR cluster` | cluster | redis | 8.2.0 | — | RESP2 |
| `bitop ANDOR command` | standalone | redis | 8.2.0 | — | RESP2 |
| `bitop ANDOR intersects first key with union of remaining keys` | standalone | redis | 8.2.0 | — | RESP2 |
| `bitop DIFF command` | cluster | redis | 8.2.0 | — | RESP2 |
| `bitop DIFF command` | standalone | redis | 8.2.0 | — | RESP2 |
| `bitop DIFF with 3 keys removes bits present in any subsequent key` | standalone | redis | 8.2.0 | — | RESP2 |
| `bitop DIFF wrongtype error` | standalone | redis | 8.2.0 | — | RESP2 |
| `bitop DIFF1 cluster` | cluster | redis | 8.2.0 | — | RESP2 |
| `bitop DIFF1 command` | standalone | redis | 8.2.0 | — | RESP2 |
| `bitop DIFF1 with 3 keys keeps bits in later keys not in first key` | standalone | redis | 8.2.0 | — | RESP2 |
| `bitop ONE cluster` | cluster | redis | 8.2.0 | — | RESP2 |
| `bitop ONE command` | standalone | redis | 8.2.0 | — | RESP2 |
| `bitop ONE sets bit iff set in exactly one input bitmap` | standalone | redis | 8.2.0 | — | RESP2 |
| `bitrangeintarray BIT and BYTE unit ranges` | both | redis | 8.12.0 | — | RESP2 |
| `bitrangeintarray ZEROS with LIMIT on single byte` | both | redis | 8.12.0 | — | RESP2 |
| `bitrangeintarray command` | both | redis | 8.12.0 | — | RESP2 |
| `bitrangeintarray missing key empty range wrongtype and arity errors` | both | redis | 8.12.0 | — | RESP2 |
| `bitrangeintarray sparse high offsets` | both | redis | 8.12.0 | — | RESP2 |
| `bitrangeintarray with LIMIT and ZEROS` | both | redis | 8.12.0 | — | RESP2 |

### Cluster (27 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `cluster countkeysinslot and getkeysinslot on empty slot` | cluster | both | 3.0.0 | 3.0.0 | RESP2 |
| `cluster countkeysinslot and getkeysinslot on populated slot` | cluster | both | 3.0.0 | 3.0.0 | RESP2 |
| `cluster crossslot error on bitop across slots` | cluster | both | 3.0.0 | 3.0.0 | RESP2 |
| `cluster crossslot error on del across slots` | cluster | both | 3.0.0 | 3.0.0 | RESP2 |
| `cluster crossslot error on mget across slots` | cluster | both | 3.0.0 | 3.0.0 | RESP2 |
| `cluster crossslot error on mset across slots` | cluster | both | 3.0.0 | 3.0.0 | RESP2 |
| `cluster crossslot error on pfmerge across slots` | cluster | both | 3.0.0 | 3.0.0 | RESP2 |
| `cluster crossslot error on rename across slots` | cluster | both | 3.0.0 | 3.0.0 | RESP2 |
| `cluster crossslot error on sunion across slots` | cluster | both | 3.0.0 | 3.0.0 | RESP2 |
| `cluster info reports ok state` | cluster | both | 3.0.0 | 3.0.0 | RESP2 |
| `cluster keyslot empty braces uses full key` | cluster | both | 3.0.0 | 3.0.0 | RESP2 |
| `cluster keyslot standard and hash-tag equivalence` | cluster | both | 3.0.0 | 3.0.0 | RESP2 |
| `cluster keyslot uses first non-empty brace pair` | cluster | both | 3.0.0 | 3.0.0 | RESP2 |
| `cluster myid returns 40-char node id` | cluster | both | 3.0.0 | 3.0.0 | RESP2 |
| `cluster nodes returns topology` | cluster | both | 3.0.0 | 3.0.0 | RESP2 |
| `cluster slots returns slot ranges` | cluster | both | 3.0.0 | 3.0.0 | RESP2 |
| `cluster crossslot error on copy across slots` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `cluster crossslot error on lmove across slots` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `cluster crossslot error on zinter across slots` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `cluster shards returns shard metadata` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `cluster myshardid command` | cluster | both | 7.2.0 | 7.2.0 | RESP2 |
| `cluster slot-stats ORDERBY KEY-COUNT LIMIT DESC` | cluster | redis | 8.2.0 | — | RESP2 |
| `cluster slot-stats SLOTSRANGE returns per-slot stats` | cluster | redis | 8.2.0 | — | RESP2 |
| `cluster slot-stats command` | cluster | both | 8.2.0 | 8.0.0 | RESP2 |
| `cluster crossslot error on msetex across slots` | cluster | both | 8.4.0 | 9.1.0 | RESP2 |
| `clusterscan command` | cluster | valkey | — | 9.1.0 | RESP2 |
| `clusterscan with MATCH and TYPE (valkey)` | cluster | valkey | — | 9.1.0 | RESP2 |

### Connection (21 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `echo command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `ping command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `select valid db and out of range error` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `client list returns connected clients` | standalone | both | 2.4.0 | 2.4.0 | RESP2 |
| `client setname and getname` | standalone | both | 2.6.9 | 2.6.9 | RESP2 |
| `client pause 0 returns OK` | standalone | both | 2.9.50 | 2.9.50 | RESP2 |
| `client id command` | standalone | both | 5.0.0 | 5.0.0 | RESP2 |
| `client list with TYPE normal filter` | standalone | both | 5.0.0 | 5.0.0 | RESP2 |
| `client tracking off is idempotent` | standalone | both | 6.0.0 | 6.0.0 | RESP2 |
| `hello 2 handshake` | standalone | both | 6.0.0 | 6.0.0 | RESP2 |
| `client info returns connection metadata` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `reset command resets connection state` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `client no-evict on and off` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `client no-touch on and off` | standalone | both | 7.2.0 | 7.2.0 | RESP2 |
| `client setinfo lib-name and lib-ver` | standalone | both | 7.2.0 | 7.2.0 | RESP2 |
| `client capa command` | standalone | valkey | — | 8.0.0 | RESP2 |
| `client list SKIPME no and MAXAGE (valkey 8.1)` | standalone | valkey | — | 8.1.0 | RESP2 |
| `client list with USER filter (valkey)` | standalone | valkey | — | 8.1.0 | RESP2 |
| `client list NOT-TYPE replica and DB 0 (valkey 9.0)` | standalone | valkey | — | 9.0.0 | RESP2 |
| `client list NOT-USER default and nonexistent error (valkey 9.0)` | standalone | valkey | — | 9.0.0 | RESP2 |
| `client list with NAME and NOT-NAME filters (valkey)` | standalone | valkey | — | 9.0.0 | RESP2 |

### Generic (122 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `arity error expire missing seconds` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `arity error rename missing dest` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `del command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `del multiple existing and missing keys` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `del multiple existing and missing keys` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `exists command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `expire command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `expire non-integer seconds error` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `expire zero and negative deletes key immediately` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `generic del missing keys returns 0` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `generic keys empty db returns empty list` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `generic sort missing key returns empty list` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `keys command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `keys glob patterns star question bracket` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `move command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `move fails when key already exists in target db` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `pttl command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `randomkey command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `randomkey empty db returns nil and populated returns key` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `rename command` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `rename command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `rename missing key error` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `renamenx command` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `renamenx command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `renamenx fails when destination exists` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `renamenx fails when destination exists` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `sort DESC ALPHA LIMIT and STORE` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `sort STORE cluster` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `sort command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `sort non-numeric without ALPHA errors` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `sort on set and sorted set` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `sort with BY and GET external pattern` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `ttl command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `type command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `wrongtype error semantics` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `expireat command` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `expireat past timestamp deletes key immediately` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `persist command` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `persist missing key and persistent key return 0` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `generic object encoding on missing key returns nil` | both | both | 2.2.3 | 2.2.3 | RESP2 |
| `object encoding command` | both | both | 2.2.3 | 2.2.3 | RESP2 |
| `object encoding for all core types` | both | both | 2.2.3 | 2.2.3 | RESP2 |
| `object refcount and idletime` | both | both | 2.2.3 | 2.2.3 | RESP2 |
| `dump command` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `dump missing key returns nil` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `generic expire on missing key returns 0` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `pexpire command` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `pexpire zero deletes key immediately` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `pexpireat command` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `restore busykey error without REPLACE` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `restore command` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `rename overwrites destination and preserves ttl` | cluster | both | 2.6.12 | 2.6.12 | RESP2 |
| `rename overwrites destination and preserves ttl` | standalone | both | 2.6.12 | 2.6.12 | RESP2 |
| `generic scan empty db returns cursor 0 and empty` | standalone | both | 2.8.0 | 2.8.0 | RESP2 |
| `scan command` | standalone | both | 2.8.0 | 2.8.0 | RESP2 |
| `scan invalid cursor error` | standalone | both | 2.8.0 | 2.8.0 | RESP2 |
| `ttl and pttl missing key -2 and persistent key -1` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `restore with REPLACE` | both | both | 3.0.0 | 3.0.0 | RESP2 |
| `wait 0 0 returns integer` | standalone | both | 3.0.0 | 3.0.0 | RESP2 |
| `exists counts duplicate key occurrences` | cluster | both | 3.0.3 | 3.0.3 | RESP2 |
| `exists counts duplicate key occurrences` | standalone | both | 3.0.3 | 3.0.3 | RESP2 |
| `generic exists multiple missing keys returns 0` | standalone | both | 3.0.3 | 3.0.3 | RESP2 |
| `rename key to itself is no-op` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `renamenx key to itself returns 0` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `touch command` | both | both | 3.2.1 | 3.2.1 | RESP2 |
| `touch counts only existing keys` | standalone | both | 3.2.1 | 3.2.1 | RESP2 |
| `touch multiple keys cluster` | cluster | both | 3.2.1 | 3.2.1 | RESP2 |
| `generic swapdb exchanges keys between db 0 and db 1` | standalone | both | 4.0.0 | 4.0.0 | RESP2 |
| `generic unlink missing keys returns 0` | standalone | both | 4.0.0 | 4.0.0 | RESP2 |
| `unlink command` | both | both | 4.0.0 | 4.0.0 | RESP2 |
| `unlink multiple keys` | cluster | both | 4.0.0 | 4.0.0 | RESP2 |
| `unlink multiple keys` | standalone | both | 4.0.0 | 4.0.0 | RESP2 |
| `restore with ABSTTL` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `restore with IDLETIME` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `type returns all core data types` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `scan with MATCH and TYPE filter` | standalone | both | 6.0.0 | 6.0.0 | RESP2 |
| `scan with TYPE` | standalone | both | 6.0.0 | 6.0.0 | RESP2 |
| `copy across DB` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `copy command` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `copy command` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `copy complex hash and list structures` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `copy complex hash cluster` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `copy missing source returns 0` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `copy preserves ttl on destination` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `copy without REPLACE fails if dest exists and succeeds with REPLACE` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `copy without REPLACE fails if dest exists and succeeds with REPLACE` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `flushdb SYNC and ASYNC` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `generic copy self raises same-object error` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `expire GT LT conflict error` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `expire GT on persistent vs expiring key` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `expire LT on persistent vs expiring key` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `expire NX XX conflict error` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `expire NX on persistent vs expiring key` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `expire XX on persistent vs expiring key` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `expire with GT / LT` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `expire with NX / XX` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `expireat NX XX GT LT` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `expireat with GT / LT` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `expireat with NX / XX` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `expiretime and pexpiretime missing -2 and persistent -1` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `expiretime command` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `generic sort_ro missing key returns empty list` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `pexpire NX XX GT LT` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `pexpire with GT / LT` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `pexpire with NX / XX` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `pexpireat NX XX GT LT` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `pexpireat with GT / LT` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `pexpireat with NX / XX` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `pexpiretime command` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `sort_ro DESC ALPHA LIMIT` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `sort_ro command` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `waitaof command` | standalone | both | 7.2.0 | 7.2.0 | RESP2 |
| `bless flag preserved on RENAME and SET overwrite until DEL` | standalone | redis | 8.12.0 | — | RESP2 |
| `bless flag preserved on RENAME cluster` | cluster | redis | 8.12.0 | — | RESP2 |
| `bless invalid flag and arity errors` | standalone | redis | 8.12.0 | — | RESP2 |
| `bless preserves TTL and key expiration` | both | redis | 8.12.0 | — | RESP2 |
| `bless scan lists blessed keys and updates on clear and del` | standalone | redis | 8.12.0 | — | RESP2 |
| `bless scan with COUNT option` | standalone | redis | 8.12.0 | — | RESP2 |
| `bless set get clear NO-EVICT lifecycle` | both | redis | 8.12.0 | — | RESP2 |
| `bless set get clear on missing key returns no such key error` | both | redis | 8.12.0 | — | RESP2 |
| `bless works across hash list set zset stream and array types` | both | redis | 8.12.0 | — | RESP2 |
| `move with REPLACE option` | standalone | valkey | — | 9.2.0 | RESP2 |

### Geo (78 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `arity error geoadd incomplete triple` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `geo geohash multiple points` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `geo georadius STORE and STOREDIST` | standalone | both | 3.2.0 | 3.2.0 | RESP2 |
| `geo wrongtype errors` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `geoadd command` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `geoadd invalid coordinates error` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `geoadd latitude out of bounds rejected` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `geodist command` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `geodist invalid unit error` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `geodist missing member returns nil` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `geodist same member returns 0` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `geodist with M / KM / FT / MI` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `geohash command` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `geohash existing and missing members` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `geopos command` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `geopos existing and missing members` | both | both | 3.2.0 | 3.2.0 | RESP2 |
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
| `georem via zrem last member deletes geo key` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `ttl preserved after geoadd` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `georadius_ro with WITHDIST ASC COUNT` | both | both | 3.2.10 | 3.2.10 | RESP2 |
| `georadiusbymember_ro command` | both | both | 3.2.10 | 3.2.10 | RESP2 |
| `georadiusbymember_ro with ASC / DESC` | both | both | 3.2.10 | 3.2.10 | RESP2 |
| `georadiusbymember_ro with COUNT` | both | both | 3.2.10 | 3.2.10 | RESP2 |
| `georadiusbymember_ro with WITHCOORD / WITHDIST / WITHHASH` | both | both | 3.2.10 | 3.2.10 | RESP2 |
| `georadiusbymember_ro with WITHDIST DESC` | both | both | 3.2.10 | 3.2.10 | RESP2 |
| `geo geosearch FROMLONLAT BYRADIUS ft and mi units` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `geoadd NX XX CH combinations` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `geoadd updates existing member coordinates` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `geoadd with CH / NX / XX` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `georadius with ANY option for COUNT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `georadius_ro with ANY option for COUNT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `georadiusbymember with ANY option for COUNT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `georadiusbymember_ro with ANY option for COUNT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearch BYBOX WITHCOORD WITHHASH` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearch COUNT with ANY` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearch FROMLONLAT BYBOX WITHDIST WITHHASH` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearch FROMMEMBER BYRADIUS ASC DESC COUNT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearch FROMMEMBER missing member error` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearch command` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearch with ASC / DESC` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearch with COUNT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearch with WITHCOORD / WITHDIST / WITHHASH` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearchstore STOREDIST` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearchstore STOREDIST` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearchstore command` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearchstore command` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearchstore empty result deletes existing dest` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearchstore with ASC / DESC` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearchstore with ASC / DESC` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearchstore with COUNT` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearchstore with COUNT` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearchstore with STOREDIST` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `geosearchstore with STOREDIST` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `geodist all 4 uppercase units` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `georadius with support for uppercase unit names` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `georadiusbymember with support for uppercase unit names` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `geosearch with support for uppercase unit names` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `geosearchstore with support for uppercase unit names` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `geosearchstore with support for uppercase unit names` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `geosearch BYPOLYGON triangle and empty polygon (valkey 9.0)` | both | valkey | — | 9.0.0 | RESP2 |
| `geosearch with BYPOLYGON` | both | valkey | — | 9.0.0 | RESP2 |
| `geosearchstore with BYPOLYGON (valkey)` | cluster | valkey | — | 9.0.0 | RESP2 |
| `geosearchstore with BYPOLYGON (valkey)` | standalone | valkey | — | 9.0.0 | RESP2 |

### Hash (153 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `arity error hget missing field` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `arity error hset missing value` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hash commands wrongtype errors` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hdel command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hexists command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hexists missing key and fields` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hget command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hget missing key and missing field` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hgetall command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hgetall on missing key returns empty` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hincrby command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hincrby crossing zero and int64 max` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hincrby int64 overflow error` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hincrby missing field negative and overflow` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hincrby non-integer error` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hincrby on negative initial value` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hkeys and hvals on missing key` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hkeys command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hlen command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hlen on missing key returns 0` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hmget command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hmget on missing key returns nulls` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hmset and hmget with missing fields` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hmset command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hmset overwrites existing and adds new fields` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hset command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hset odd field-value arity error` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hsetnx command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hsetnx new vs existing field` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hsetnx on existing field preserves old value` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hsetnx on missing key creates hash` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hvals command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `ttl preserved after hincrby` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `ttl preserved after hset and hdel` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `hdel duplicate field in same call counts once` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `hdel missing key returns 0` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `hdel removes key when last field deleted` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `hdel with multiple field` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `hincrbyfloat command` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `hincrbyfloat inf rejected` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `hincrbyfloat missing negative and non-float error` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `hincrbyfloat on missing key creates hash` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `hincrbyfloat scientific notation` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `hincrbyfloat strips trailing zeros` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `hscan MATCH no matches returns empty list` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `hscan basic and MATCH` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `hscan command` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `hscan invalid cursor error` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `hscan missing key` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `hscan with COUNT hint returns all small hash entries` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `hscan with MATCH and COUNT` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `hscan wrongtype error` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `hash long value triggers hashtable encoding cleanly` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `hash utf8 field names and values` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `hset binary field and value` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `hset empty field name and empty value` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `hstrlen command` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `hstrlen missing key field and empty value` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `hash 20 fields set get del len consistency` | both | both | 4.0.0 | 4.0.0 | RESP2 |
| `hkeys and hvals populated` | both | both | 4.0.0 | 4.0.0 | RESP2 |
| `hset command with multiple field and value` | both | both | 4.0.0 | 4.0.0 | RESP2 |
| `hset duplicate field in same command last value wins` | both | both | 4.0.0 | 4.0.0 | RESP2 |
| `hset multiple fields and overwrite count` | both | both | 4.0.0 | 4.0.0 | RESP2 |
| `hrandfield command` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `hrandfield count 0 returns empty` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `hrandfield missing key single and count` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `hrandfield negative count allows duplicates` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `hrandfield negative count with WITHVALUES` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `hrandfield positive count WITHVALUES` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `hrandfield positive count WITHVALUES returns even list` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `hrandfield positive count smaller than hlen` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `hrandfield positive count unique` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `hrandfield single returns member string` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `hrandfield with COUNT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `hrandfield with WITHVALUES` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `hrandfield wrongtype error` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `hexpire GT skips persistent field` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpire GT updates only when new ttl is greater` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpire GT+LT conflict error` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpire LT skips when new ttl is greater` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpire LT succeeds on persistent field` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpire NX skips field with existing expiry` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpire NX succeeds on persistent field` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpire NX+XX conflict error` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpire XX skips persistent field` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpire XX updates field with existing expiry` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpire basic and missing fields` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpire deletes hash key when last field expires immediately` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpire immediate deletion with 0` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpire mixed existing persistent and missing fields` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpire multiple fields with mixed outcomes under GT` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpire multiple fields with mixed outcomes under LT` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpire negative seconds rejected error` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpire on missing key returns -2 per field` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpire with GT and LT` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpire with NX and XX` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpire wrongtype error` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpireat NX XX GT LT` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpireat and hexpiretime commands` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpireat past timestamp deletes field` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpiretime and hpexpiretime on missing key` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hpersist command` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hpersist on missing key` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hpersist preserves hash key and removes only field ttl` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hpexpire NX XX GT LT` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hpexpire and hpttl commands` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hpexpire negative ms rejected error` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hpexpire zero deletes field immediately` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hpexpireat NX XX GT LT` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hpexpireat and hpexpiretime commands` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hpexpireat past timestamp deletes field` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hpexpireat sets ms timestamp visible in httl and hpttl` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hscan NOVALUES on missing key returns empty list` | both | redis | 7.4.0 | — | RESP2 |
| `hscan NOVALUES with MATCH and COUNT` | both | redis | 7.4.0 | — | RESP2 |
| `hscan with NOVALUES` | both | redis | 7.4.0 | — | RESP2 |
| `hset overwriting field clears field ttl` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `httl and hpttl on missing key` | both | both | 7.4.0 | 9.0.0 | RESP2 |
| `hexpire hsetex hgetex hgetdel cluster` | cluster | both | 8.0.0 | 9.1.0 | RESP2 |
| `hgetdel command` | both | both | 8.0.0 | 9.1.0 | RESP2 |
| `hgetdel duplicate field in request` | both | both | 8.0.0 | 9.1.0 | RESP2 |
| `hgetdel on missing key returns nulls` | both | both | 8.0.0 | 9.1.0 | RESP2 |
| `hgetdel removing last field auto-deletes hash key` | both | redis | 8.0.0 | — | RESP2 |
| `hgetdel returns values in requested order` | both | both | 8.0.0 | 9.1.0 | RESP2 |
| `hgetdel wrongtype error` | both | both | 8.0.0 | 9.1.0 | RESP2 |
| `hgetex EX updates ttl only for requested fields` | both | both | 8.0.0 | 9.0.0 | RESP2 |
| `hgetex PERSIST on persistent field keeps -1` | both | both | 8.0.0 | 9.0.0 | RESP2 |
| `hgetex PERSIST removes field TTL and returns values` | both | redis | 8.0.0 | — | RESP2 |
| `hgetex PXAT sets absolute ms expiry` | both | both | 8.0.0 | 9.0.0 | RESP2 |
| `hgetex on missing key returns nulls` | both | both | 8.0.0 | 9.0.0 | RESP2 |
| `hgetex with EX and PERSIST` | both | both | 8.0.0 | 9.0.0 | RESP2 |
| `hgetex with PX EXAT PXAT` | both | both | 8.0.0 | 9.0.0 | RESP2 |
| `hgetex without expiry options acts like hmget` | both | both | 8.0.0 | 9.0.0 | RESP2 |
| `hgetex wrongtype error` | both | both | 8.0.0 | 9.0.0 | RESP2 |
| `hsetex FNX and FXX all-or-nothing semantics with KEEPTTL` | both | redis | 8.0.0 | — | RESP2 |
| `hsetex FNX on missing key creates hash` | both | both | 8.0.0 | 9.0.0 | RESP2 |
| `hsetex FNX partial overlap aborts all` | both | both | 8.0.0 | 9.0.0 | RESP2 |
| `hsetex FNX with PX sets ms ttl on all fields` | both | both | 8.0.0 | 9.0.0 | RESP2 |
| `hsetex FXX on existing fields updates and sets ttl` | both | both | 8.0.0 | 9.0.0 | RESP2 |
| `hsetex FXX partial missing aborts all` | both | both | 8.0.0 | 9.0.0 | RESP2 |
| `hsetex KEEPTTL on persistent field keeps -1` | both | both | 8.0.0 | 9.0.0 | RESP2 |
| `hsetex basic with EX` | both | both | 8.0.0 | 9.0.0 | RESP2 |
| `hsetex with EXAT and PXAT` | both | both | 8.0.0 | 9.0.0 | RESP2 |
| `hsetex with FNX and FXX` | both | both | 8.0.0 | 9.0.0 | RESP2 |
| `hsetex with PX and KEEPTTL` | both | both | 8.0.0 | 9.0.0 | RESP2 |
| `hsetex without ttl sets persistent fields` | both | both | 8.0.0 | 9.0.0 | RESP2 |
| `hsetex wrongtype error` | both | both | 8.0.0 | 9.0.0 | RESP2 |
| `himport discard returns 1 for existing 0 for missing and discardall clears all` | standalone | redis | 8.10.0 | — | RESP2 |
| `himport imported hash supports mutations hset hdel hincrby and hexpire` | standalone | redis | 8.10.0 | — | RESP2 |
| `himport prepare set and standard hash read commands` | standalone | redis | 8.10.0 | — | RESP2 |
| `himport rejects overwriting existing key of another type` | standalone | redis | 8.10.0 | — | RESP2 |
| `himport set multiple keys sharing same prepared fieldset` | standalone | redis | 8.10.0 | — | RESP2 |
| `himport set with unknown fieldset or wrong value count errors` | standalone | redis | 8.10.0 | — | RESP2 |
| `hsetex key-level NX and XX (valkey 9.1)` | both | valkey | — | 9.1.0 | RESP2 |

### Hyperloglog (20 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `hll corrupted string error` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `hll pfadd single and repeated elements idempotent` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `hll pfcount empty after merge of missing keys` | standalone | both | 2.8.9 | 2.8.9 | RESP2 |
| `pfadd 20 distinct elements exact count` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `pfadd command` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `pfadd duplicate returns 0` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `pfadd empty creates key with count 0` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `pfcount 3 keys cluster` | cluster | both | 2.8.9 | 2.8.9 | RESP2 |
| `pfcount command` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `pfcount missing key returns 0` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `pfcount union across multiple keys` | cluster | both | 2.8.9 | 2.8.9 | RESP2 |
| `pfcount union across multiple keys` | standalone | both | 2.8.9 | 2.8.9 | RESP2 |
| `pfmerge 3 keys cluster` | cluster | both | 2.8.9 | 2.8.9 | RESP2 |
| `pfmerge combines and includes missing source` | cluster | both | 2.8.9 | 2.8.9 | RESP2 |
| `pfmerge combines and includes missing source` | standalone | both | 2.8.9 | 2.8.9 | RESP2 |
| `pfmerge command` | cluster | both | 2.8.9 | 2.8.9 | RESP2 |
| `pfmerge command` | standalone | both | 2.8.9 | 2.8.9 | RESP2 |
| `pfmerge into existing destination preserves existing elements` | cluster | both | 2.8.9 | 2.8.9 | RESP2 |
| `pfmerge into existing destination preserves existing elements` | standalone | both | 2.8.9 | 2.8.9 | RESP2 |
| `ttl preserved after pfadd` | both | both | 2.8.9 | 2.8.9 | RESP2 |

### List (154 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `arity error lpush missing element` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `arity error lrange missing stop` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lindex command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lindex on missing key returns nil` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lindex positive negative and oob` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `list utf8 elements push index rem` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `list wrongtype errors` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `llen command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `llen on missing key returns 0` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lpop command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lpop deletes key when last element popped` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lpush binary elements` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lpush command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lrange command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lrange negative and out of bounds` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lrange non-integer index error` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lrem command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lrem count larger than occurrences removes all matches` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lrem deletes key when all elements removed` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lrem negative count larger than occurrences removes all from tail` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lrem non-matching element returns 0` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lrem on missing key returns 0` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lrem positive negative and zero count` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lset command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lset first middle and last elements` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lset negative index out of range error` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lset on missing key error` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `lset positive negative and oob error` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `ltrim command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `ltrim negative start before beginning clamps to 0` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `ltrim on missing key returns OK` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `ltrim shrinks and deletes when empty` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `ltrim single element keep` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `ltrim start > stop deletes key` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `rpop command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `rpop deletes key when last element popped` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `rpush command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `ttl preserved after lpush rpop lset` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `rpoplpush command` | cluster | both | 1.2.0 | 1.2.0 | RESP2 |
| `rpoplpush command` | standalone | both | 1.2.0 | 1.2.0 | RESP2 |
| `rpoplpush deletes empty source` | cluster | both | 1.2.0 | 1.2.0 | RESP2 |
| `rpoplpush deletes empty source` | standalone | both | 1.2.0 | 1.2.0 | RESP2 |
| `rpoplpush self rotate` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `blpop and brpop immediate multi-key` | cluster | both | 2.0.0 | 2.0.0 | RESP2 |
| `blpop and brpop immediate multi-key` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `blpop command` | cluster | both | 2.0.0 | 2.0.0 | RESP2 |
| `blpop command` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `brpop command` | cluster | both | 2.0.0 | 2.0.0 | RESP2 |
| `brpop command` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `brpoplpush cluster` | cluster | both | 2.2.0 | 2.2.0 | RESP2 |
| `brpoplpush command` | cluster | both | 2.2.0 | 2.2.0 | RESP2 |
| `brpoplpush command` | standalone | both | 2.2.0 | 2.2.0 | RESP2 |
| `brpoplpush immediate pop` | standalone | both | 2.2.0 | 2.2.0 | RESP2 |
| `linsert AFTER last element appends` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `linsert BEFORE first element prepends` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `linsert before after missing pivot and missing key` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `linsert command` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `linsert targets first matching pivot on duplicates` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `lpushx command` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `rpushx command` | cluster | both | 2.2.0 | 2.2.0 | RESP2 |
| `rpushx command` | standalone | both | 2.2.0 | 2.2.0 | RESP2 |
| `list 30 elements rpush lrange lindex ltrim` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `lpush and rpush ordering` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `lpush single and multi returns new length` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `lpush with multiple element` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `rpush single and multi preserves insertion order` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `rpush with multiple element` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `lpushx and rpushx on missing vs existing` | both | both | 4.0.0 | 4.0.0 | RESP2 |
| `lpushx multiple elements prepends in order` | both | both | 4.0.0 | 4.0.0 | RESP2 |
| `lpushx with multiple element` | both | both | 4.0.0 | 4.0.0 | RESP2 |
| `rpushx multiple elements appends in order` | both | both | 4.0.0 | 4.0.0 | RESP2 |
| `rpushx with multiple element` | cluster | both | 4.0.0 | 4.0.0 | RESP2 |
| `rpushx with multiple element` | standalone | both | 4.0.0 | 4.0.0 | RESP2 |
| `blpop with double timeout` | cluster | both | 6.0.0 | 6.0.0 | RESP2 |
| `blpop with double timeout` | standalone | both | 6.0.0 | 6.0.0 | RESP2 |
| `brpop with double timeout` | cluster | both | 6.0.0 | 6.0.0 | RESP2 |
| `brpop with double timeout` | standalone | both | 6.0.0 | 6.0.0 | RESP2 |
| `brpoplpush with double timeout` | cluster | both | 6.0.0 | 6.0.0 | RESP2 |
| `brpoplpush with double timeout` | standalone | both | 6.0.0 | 6.0.0 | RESP2 |
| `list binary pivot linsert and lpos` | both | both | 6.0.6 | 6.0.6 | RESP2 |
| `lpos MAXLEN 0 means unlimited` | both | both | 6.0.6 | 6.0.6 | RESP2 |
| `lpos MAXLEN stops search early` | both | both | 6.0.6 | 6.0.6 | RESP2 |
| `lpos RANK 0 rejected error` | both | both | 6.0.6 | 6.0.6 | RESP2 |
| `lpos RANK exceeding occurrences returns nil` | both | both | 6.0.6 | 6.0.6 | RESP2 |
| `lpos basic rank count maxlen` | both | both | 6.0.6 | 6.0.6 | RESP2 |
| `lpos command` | both | both | 6.0.6 | 6.0.6 | RESP2 |
| `lpos negative RANK with COUNT` | both | both | 6.0.6 | 6.0.6 | RESP2 |
| `lpos negative RANK with MAXLEN scans from tail` | both | both | 6.0.6 | 6.0.6 | RESP2 |
| `lpos on missing key returns nil or empty with COUNT` | both | both | 6.0.6 | 6.0.6 | RESP2 |
| `lpos with COUNT` | both | both | 6.0.6 | 6.0.6 | RESP2 |
| `lpos with MAXLEN` | both | both | 6.0.6 | 6.0.6 | RESP2 |
| `lpos with RANK` | both | both | 6.0.6 | 6.0.6 | RESP2 |
| `lpos with RANK, COUNT and MAXLEN` | both | both | 6.0.6 | 6.0.6 | RESP2 |
| `blmove command` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `blmove command` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `blmove immediate pop` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `blmove immediate pop` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `lmove LEFT LEFT and RIGHT RIGHT` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `lmove LEFT LEFT and RIGHT RIGHT` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `lmove LEFT RIGHT` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `lmove LEFT RIGHT cluster` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `lmove RIGHT LEFT` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `lmove RIGHT LEFT cluster` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `lmove command` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `lmove command` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `lmove deletes empty source key` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `lmove deletes empty source key` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `lmove missing source returns nil` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `lmove missing source returns nil` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `lmove self rotate` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `lmove wrongtype source or dest error` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `lpop and rpop on missing key` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `lpop and rpop with count 0 and exceeding length` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `lpop count 1 returns single-element array` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `lpop negative count error` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `lpop with COUNT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `rpop count 1 returns single-element array` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `rpop negative count error` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `rpop with COUNT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `blmpop LEFT cluster` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `blmpop command` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `blmpop immediate pop LEFT` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `blmpop immediate pop RIGHT` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `blmpop skips empty first key` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `blmpop skips empty first key` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `blmpop with COUNT` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `blmpop with COUNT` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `lmpop LEFT single without COUNT` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `lmpop RIGHT with COUNT exceeding length deletes key` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `lmpop all empty returns nil` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `lmpop all empty returns nil` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `lmpop command` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `lmpop last element deletes list key` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `lmpop priority picks first non-empty key` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `lmpop priority picks first non-empty key` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `lmpop skips empty first key` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `lmpop skips empty first key` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `lmpop with COUNT` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `lmpop with COUNT` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `blmovem command` | standalone | redis | 8.10.0 | — | RESP2 |
| `blmovem immediate BULK and EXACTLY` | standalone | redis | 8.10.0 | — | RESP2 |
| `blmovem immediate cluster hash-tag keys` | cluster | redis | 8.10.0 | — | RESP2 |
| `blmovem wrongtype returns error` | standalone | redis | 8.10.0 | — | RESP2 |
| `lmovem BULK ordering and EXACTLY` | standalone | redis | 8.10.0 | — | RESP2 |
| `lmovem COUNT larger than source moves all and deletes source` | standalone | redis | 8.10.0 | — | RESP2 |
| `lmovem EXACTLY fails atomically when source has fewer elements` | standalone | redis | 8.10.0 | — | RESP2 |
| `lmovem LEFT LEFT OBO vs BULK ordering` | standalone | redis | 8.10.0 | — | RESP2 |
| `lmovem RIGHT LEFT COUNT OBO vs BULK` | standalone | redis | 8.10.0 | — | RESP2 |
| `lmovem RIGHT RIGHT OBO vs BULK ordering` | standalone | redis | 8.10.0 | — | RESP2 |
| `lmovem command` | cluster | redis | 8.10.0 | — | RESP2 |
| `lmovem command` | standalone | redis | 8.10.0 | — | RESP2 |
| `lmovem missing source returns nil` | standalone | redis | 8.10.0 | — | RESP2 |
| `lmovem self-rotation source equals destination` | standalone | redis | 8.10.0 | — | RESP2 |
| `lmovem wrongtype on source or destination` | standalone | redis | 8.10.0 | — | RESP2 |

### Pathhash (51 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `arity error phset missing fields (valkey 9.2)` | both | valkey | — | 9.2.0 | RESP2 |
| `pathhash COPY and RENAME cluster (valkey 9.2)` | cluster | valkey | — | 9.2.0 | RESP2 |
| `pathhash expire and ttl lifecycle (valkey)` | both | valkey | — | 9.2.0 | RESP2 |
| `pathhash generic key operations TYPE COPY RENAME DEL` | standalone | valkey | — | 9.2.0 | RESP2 |
| `pathhash wrongtype errors` | both | valkey | — | 9.2.0 | RESP2 |
| `phdel missing key path and field return 0 (valkey)` | both | valkey | — | 9.2.0 | RESP2 |
| `phdel multiple fields in single command (valkey 9.2)` | both | valkey | — | 9.2.0 | RESP2 |
| `phdel non-last path keeps key alive (valkey)` | both | valkey | — | 9.2.0 | RESP2 |
| `phdel single field multiple fields and auto-delete key` | both | valkey | — | 9.2.0 | RESP2 |
| `phdel without fields deletes entire path payload` | both | valkey | — | 9.2.0 | RESP2 |
| `phget on missing key path and field` | both | valkey | — | 9.2.0 | RESP2 |
| `phgetall on missing key and missing path` | both | valkey | — | 9.2.0 | RESP2 |
| `phmget duplicate fields and paths preserve order (valkey 9.2)` | both | valkey | — | 9.2.0 | RESP2 |
| `phmset and phmget across multiple paths` | both | valkey | — | 9.2.0 | RESP2 |
| `phmset overwrites existing path fields and adds new paths (valkey)` | both | valkey | — | 9.2.0 | RESP2 |
| `phpathcount nested hierarchy prefixes (valkey 9.2)` | both | valkey | — | 9.2.0 | RESP2 |
| `phpathcount total and with PREFIX filter` | both | valkey | — | 9.2.0 | RESP2 |
| `phpathdel WITHSUBPATHS byte prefix semantics (valkey)` | both | valkey | — | 9.2.0 | RESP2 |
| `phpathdel exact last path deletes key (valkey)` | both | valkey | — | 9.2.0 | RESP2 |
| `phpathdel exact vs WITHSUBPATHS` | both | valkey | — | 9.2.0 | RESP2 |
| `phpathdel missing key and missing path return 0 (valkey)` | both | valkey | — | 9.2.0 | RESP2 |
| `phpathdel root with WITHSUBPATHS deletes entire key (valkey 9.2)` | both | valkey | — | 9.2.0 | RESP2 |
| `phpathexists missing key and paths` | both | valkey | — | 9.2.0 | RESP2 |
| `phpathexists phpathcount phprefixes phdel phpathdel` | both | valkey | — | 9.2.0 | RESP2 |
| `phpathscan basic and PREFIX lexicographic order` | both | valkey | — | 9.2.0 | RESP2 |
| `phpathscan non-matching prefix returns empty (valkey 9.2)` | both | valkey | — | 9.2.0 | RESP2 |
| `phpathscan on missing key returns cursor 0 and empty (valkey)` | both | valkey | — | 9.2.0 | RESP2 |
| `phpathscan pagination with COUNT 1 (valkey)` | both | valkey | — | 9.2.0 | RESP2 |
| `phprefixes EXCLUDESELF with COUNT and LENGTHS (valkey)` | both | valkey | — | 9.2.0 | RESP2 |
| `phprefixes WITHVALUES EXCLUDESELF COUNT (valkey 9.2)` | both | valkey | — | 9.2.0 | RESP2 |
| `phprefixes basic longest-to-shortest` | both | valkey | — | 9.2.0 | RESP2 |
| `phprefixes no matching ancestors returns empty (valkey)` | both | valkey | — | 9.2.0 | RESP2 |
| `phprefixes on missing key returns empty (valkey)` | both | valkey | — | 9.2.0 | RESP2 |
| `phprefixes with COUNT and LENGTHS` | both | valkey | — | 9.2.0 | RESP2 |
| `phprefixes with EXCLUDESELF` | both | valkey | — | 9.2.0 | RESP2 |
| `phprefixes with MAXPATHLEN` | both | valkey | — | 9.2.0 | RESP2 |
| `phprefixes with WITHVALUES (valkey)` | both | valkey | — | 9.2.0 | RESP2 |
| `phscan MATCH no match returns empty (valkey 9.2)` | both | valkey | — | 9.2.0 | RESP2 |
| `phscan iterates fields with MATCH` | both | valkey | — | 9.2.0 | RESP2 |
| `phscan on missing key and missing path (valkey)` | both | valkey | — | 9.2.0 | RESP2 |
| `phset FNX on existing path with new field still aborts if any field exists (valkey)` | both | valkey | — | 9.2.0 | RESP2 |
| `phset FNX succeeds only if no fields exist at path` | both | valkey | — | 9.2.0 | RESP2 |
| `phset FXX fails if path exists but field missing (valkey 9.2)` | both | valkey | — | 9.2.0 | RESP2 |
| `phset FXX succeeds only if all fields already exist` | both | valkey | — | 9.2.0 | RESP2 |
| `phset binary field and value (valkey)` | both | valkey | — | 9.2.0 | RESP2 |
| `phset empty field value and utf8 path (valkey)` | both | valkey | — | 9.2.0 | RESP2 |
| `phset overwrites existing field and adds new field` | both | valkey | — | 9.2.0 | RESP2 |
| `phset phget cluster hash-tag key (valkey)` | cluster | valkey | — | 9.2.0 | RESP2 |
| `phset phget phgetall commands` | both | valkey | — | 9.2.0 | RESP2 |
| `phset root path and deep nested path (valkey)` | both | valkey | — | 9.2.0 | RESP2 |
| `ttl preserved after phset and phdel (valkey 9.2)` | both | valkey | — | 9.2.0 | RESP2 |

### Pubsub (22 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `psubscribe command` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `publish command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `publish to channel with no subscribers returns 0` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `punsubscribe command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `subscribe command` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `unsubscribe command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `pubsub channels command` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `pubsub channels with pattern returns list` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `pubsub numpat command` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `pubsub numpat returns integer` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `pubsub numsub command` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `pubsub numsub multiple channels` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `psubscribe with RESET` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `subscribe with RESET` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `pubsub shardchannels command` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `pubsub shardchannels with pattern` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `pubsub shardnumsub command` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `pubsub shardnumsub multiple channels` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `spublish command` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `spublish to shard channel with no subscribers returns 0` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `ssubscribe command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `sunsubscribe command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |

### Resp3 (64 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `resp3 acl getuser returns map` | standalone | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 bitfield returns integer array` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 eval lua bool true false and nil` | standalone | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 geodist returns float` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 get missing key returns null` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 hello 3 handshake` | standalone | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 hello 3 returns server and version fields` | standalone | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 hget lindex missing return null` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 hgetall empty hash returns empty map` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 hgetall returns map` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 hkeys and hvals return lists` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 hscan returns cursor and flat list` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 mget mixed values and null` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 mset and set return OK` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 multi exec returns array of typed replies` | standalone | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 ping and echo return strings` | standalone | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 sinter sunion sdiff return sets` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 smembers empty set returns empty` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 smembers returns set` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 sscan returns cursor and list` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 xinfo consumers returns list of maps` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 xinfo groups returns list of maps` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 xinfo stream returns map` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 xpending summary returns list` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 xrange returns nested entries` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 xread multiple streams returns map` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 xread returns map keyed by stream name` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 xreadgroup returns map keyed by stream name` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 zincrby returns float` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 zpopmin and zpopmax return nested pairs with floats` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 zrange withscores returns nested pairs` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 zrangebyscore WITHSCORES returns nested pairs` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 zrevrange WITHSCORES returns nested pairs` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 zrevrangebyscore WITHSCORES returns nested pairs` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 zscan returns cursor and flat list` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 zscore missing member returns null` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 zscore returns double` | both | both | 6.0.0 | 6.0.0 | RESP3 |
| `resp3 hrandfield WITHVALUES returns nested pairs` | both | both | 6.2.0 | 6.2.0 | RESP3 |
| `resp3 hrandfield negative count WITHVALUES returns nested pairs` | both | both | 6.2.0 | 6.2.0 | RESP3 |
| `resp3 zinter zunion zdiff WITHSCORES return nested pairs` | both | both | 6.2.0 | 6.2.0 | RESP3 |
| `resp3 zmscore returns floats and null` | both | both | 6.2.0 | 6.2.0 | RESP3 |
| `resp3 zrandmember WITHSCORES returns nested pairs` | both | both | 6.2.0 | 6.2.0 | RESP3 |
| `resp3 zrange BYSCORE WITHSCORES returns nested float pairs` | both | both | 6.2.0 | 6.2.0 | RESP3 |
| `resp3 zunion WITHSCORES returns nested float pairs` | both | both | 6.2.0 | 6.2.0 | RESP3 |
| `resp3 command docs returns map` | standalone | both | 7.0.0 | 7.0.0 | RESP3 |
| `resp3 function stats returns map` | standalone | both | 7.0.0 | 7.0.0 | RESP3 |
| `resp3 lmpop and zmpop in RESP3` | both | both | 7.0.0 | 7.0.0 | RESP3 |
| `resp3 zmpop returns nested float scores` | both | both | 7.0.0 | 7.0.0 | RESP3 |
| `resp3 zrank WITHSCORE returns index and float` | both | both | 7.2.0 | 7.2.0 | RESP3 |
| `resp3 zrevrank WITHSCORE returns index and float` | both | both | 7.2.0 | 7.2.0 | RESP3 |
| `resp3 hexpire and httl in RESP3` | both | both | 7.4.0 | 9.0.0 | RESP3 |
| `resp3 hexpiretime and hpexpiretime return int arrays` | both | both | 7.4.0 | 9.0.0 | RESP3 |
| `resp3 hscan NOVALUES returns flat field list (redis)` | both | redis | 7.4.0 | — | RESP3 |
| `resp3 vinfo returns map (redis)` | both | redis | 8.0.0 | — | RESP3 |
| `resp3 vsim WITHATTRIBS returns map of JSON strings (redis)` | both | redis | 8.0.0 | — | RESP3 |
| `resp3 vsim WITHSCORES returns map of floats (redis)` | both | redis | 8.0.0 | — | RESP3 |
| `resp3 xinfo stream includes IDMP fields (redis)` | both | redis | 8.6.0 | — | RESP3 |
| `resp3 arinfo returns map (redis)` | both | redis | 8.8.0 | — | RESP3 |
| `resp3 increx returns 2-element array (redis)` | both | redis | 8.8.0 | — | RESP3 |
| `resp3 bless get returns array of flags (redis)` | both | redis | 8.12.0 | — | RESP3 |
| `resp3 phget phmget phpathscan in RESP3 (valkey 9.2)` | both | valkey | — | 9.2.0 | RESP3 |
| `resp3 phgetall returns map (valkey)` | both | valkey | — | 9.2.0 | RESP3 |
| `resp3 phprefixes WITHVALUES returns nested maps (valkey)` | both | valkey | — | 9.2.0 | RESP3 |
| `resp3 phscan returns cursor and flat field-value pairs (valkey 9.2)` | both | valkey | — | 9.2.0 | RESP3 |

### Scripting (42 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `eval command` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `eval lua bit library operations` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `eval lua cjson encode and decode` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `eval lua cmsgpack pack and unpack` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `eval lua data types int string table bool nil` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `eval lua redis.pcall catches error` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `eval lua redis.sha1hex` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `eval lua status_reply and error_reply` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `eval lua struct pack and unpack` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `eval multi-key same-slot cluster` | cluster | both | 2.6.0 | 2.6.0 | RESP2 |
| `eval with KEYS and ARGV` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `eval with cluster hash-tag keys` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `evalsha NOSCRIPT error on unknown sha` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `evalsha command` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `script exists command` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `script flush command` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `script load command` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `script exists and script flush` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `script flush with ASYNC` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `script flush with SYNC` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `eval_ro allows read commands` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `eval_ro blocks write commands` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `eval_ro command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `evalsha_ro command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `evalsha_ro executes loaded readonly script` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `fcall command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `fcall_ro command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `fcall_ro requires no-writes flag` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `function delete command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `function delete removes only target library` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `function flush command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `function flush with ASYNC` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `function flush with SYNC` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `function list command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `function list empty after flush` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `function list with LIBRARYNAME and WITHCODE` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `function load REPLACE updates existing library` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `function load command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `function load duplicate without REPLACE errors` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `function restore command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `function stats command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `script show command` | standalone | valkey | — | 8.0.0 | RESP2 |

### Server (47 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `dbsize command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `flushall command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `flushdb command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `info memory and stats sections` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `info server section` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `lastsave returns unix timestamp` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `config resetstat` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `time command` | standalone | both | 2.6.0 | 2.6.0 | RESP2 |
| `role command returns master/primary role` | standalone | both | 2.8.12 | 2.8.12 | RESP2 |
| `command count` | standalone | both | 2.8.13 | 2.8.13 | RESP2 |
| `command getkeys for mset and zunionstore` | standalone | both | 2.8.13 | 2.8.13 | RESP2 |
| `command info for get and set` | standalone | both | 2.8.13 | 2.8.13 | RESP2 |
| `flushall with async` | standalone | both | 4.0.0 | 4.0.0 | RESP2 |
| `flushdb with async` | standalone | both | 4.0.0 | 4.0.0 | RESP2 |
| `slowlog len and reset commands` | both | both | 4.0.0 | 4.0.0 | RESP2 |
| `swapdb command` | standalone | both | 4.0.0 | 4.0.0 | RESP2 |
| `acl cat returns categories and string commands` | standalone | both | 6.0.0 | 6.0.0 | RESP2 |
| `acl genpass default and custom bits` | standalone | both | 6.0.0 | 6.0.0 | RESP2 |
| `acl list returns list of rules` | standalone | both | 6.0.0 | 6.0.0 | RESP2 |
| `acl log records failed auth or dryrun cleanly` | standalone | both | 6.0.0 | 6.0.0 | RESP2 |
| `acl log reset and read` | standalone | both | 6.0.0 | 6.0.0 | RESP2 |
| `acl users contains default` | standalone | both | 6.0.0 | 6.0.0 | RESP2 |
| `acl whoami returns default` | standalone | both | 6.0.0 | 6.0.0 | RESP2 |
| `flushall with sync` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `flushdb with sync` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `acl setuser getuser dryrun deluser lifecycle` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `acl setuser read-only vs write-only key patterns (valkey/redis 7.0)` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `acl setuser with category permissions and dryrun` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `command docs for get` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `command getkeysandflags` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `command list FILTERBY ACLCAT string` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `command list FILTERBY PATTERN get*` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `config get single and multiple patterns` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `commandlog get and help (valkey)` | standalone | valkey | — | 8.1.0 | RESP2 |
| `commandlog large-request and large-reply reset and len (valkey 8.1)` | standalone | valkey | — | 8.1.0 | RESP2 |
| `commandlog len and reset` | standalone | valkey | — | 8.1.0 | RESP2 |
| `hotkeys start get stop reset` | standalone | redis | 8.6.0 | — | RESP2 |
| `hotkeys start metrics CPU and NET with COUNT SAMPLE stop get reset` | standalone | redis | 8.6.0 | — | RESP2 |
| `hotkeys stop when idle returns nil and reset returns OK` | standalone | redis | 8.6.0 | — | RESP2 |
| `acl setuser database permission rules (valkey 9.1)` | standalone | valkey | — | 9.1.0 | RESP2 |
| `acl delrole fails while assigned to user (valkey 9.2)` | standalone | valkey | — | 9.2.0 | RESP2 |
| `acl digest returns hex string (valkey)` | standalone | valkey | — | 9.2.0 | RESP2 |
| `acl getrole missing returns nil (valkey 9.2)` | standalone | valkey | — | 9.2.0 | RESP2 |
| `acl role assigned to user enforces permissions (valkey 9.2)` | standalone | valkey | — | 9.2.0 | RESP2 |
| `acl setrole getrole roles delrole` | standalone | valkey | — | 9.2.0 | RESP2 |
| `config info (valkey)` | standalone | valkey | — | 9.2.0 | RESP2 |
| `hotkeys get and reset (valkey 9.2)` | standalone | valkey | — | 9.2.0 | RESP2 |

### Set (131 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `arity error sadd missing member` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `sadd binary member` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `sadd command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `scard command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `scard on missing key returns 0` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `sdiff 3 sets cluster` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `sdiff and sdiffstore multi-set` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `sdiff and sdiffstore multi-set` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `sdiff command` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `sdiff command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `sdiff with identical sets returns empty` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `sdiff with missing first set returns empty` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `sdiff with missing second set returns full first set` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `sdiffstore cluster` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `sdiffstore command` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `sdiffstore command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `sdiffstore deletes dest when result empty` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `set wrongtype errors` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `sinter 3 sets cluster` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `sinter command` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `sinter command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `sinter single set returns its members` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `sinter subset and identical sets` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `sinter three sets and empty intersection` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `sinter three sets and empty intersection` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `sinterstore command` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `sinterstore command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `sinterstore overwrites destination and deletes if empty` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `sinterstore overwrites destination and deletes if empty` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `sinterstore overwrites existing string destination` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `sinterstore overwrites existing string destination` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `sismember command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `sismember missing key and members` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `smembers command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `smembers on missing key returns empty` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `smove command` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `smove command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `smove creates destination set if absent` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `smove creates destination set if absent` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `smove existing missing and overwrite` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `smove existing missing and overwrite` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `smove last member deletes source set key` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `smove missing source returns 0` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `smove same source and dest with existing member` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `smove wrongtype destination error` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `spop command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `spop single deletes key when last element popped` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `srandmember command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `srem command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `sunion 3 sets cluster` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `sunion 3 sets deduplicates` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `sunion and sunionstore with missing sets` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `sunion and sunionstore with missing sets` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `sunion command` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `sunion command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `sunion single set and empty sets` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `sunionstore command` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `sunionstore command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `sunionstore deletes dest if all sources missing` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `ttl preserved after sadd and srem` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `sadd duplicates and scard` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `sadd integer and string encoding transition` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `sadd with multiple members` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `set intset to hashtable upgrade preserves integer members` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `set utf8 members add ismember rem` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `srem deletes key when last member removed` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `srem missing key returns 0` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `srem with multiple member` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `srandmember count 1 returns array while no-count returns string` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `srandmember missing 0 positive and negative` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `srandmember negative count larger than cardinality` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `srandmember positive count never duplicates` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `srandmember with COUNT` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `ttl cleared on destination overwrite by sunionstore` | standalone | both | 2.6.12 | 2.6.12 | RESP2 |
| `sscan MATCH no match returns empty` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `sscan basic and MATCH` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `sscan command` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `sscan missing key` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `sscan with COUNT hint` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `sscan with MATCH and COUNT` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `spop count 1 returns array while no-count returns string` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `spop missing single count 0 and >card` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `spop negative count error` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `spop with COUNT` | both | both | 3.2.0 | 3.2.0 | RESP2 |
| `set intset 16 to 32 to 64 bit upgrade preserves members` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `smismember command` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `smismember missing key and mixed` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `sintercard 3 sets with LIMIT` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `sintercard 3 sets with LIMIT` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `sintercard command` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `sintercard command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `sintercard empty and limit 0 means unlimited` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `sintercard empty and limit 0 means unlimited` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `sintercard negative limit error` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `sintercard with LIMIT` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `sintercard with LIMIT` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `sdiffcard command` | cluster | redis | 8.10.0 | — | RESP2 |
| `sdiffcard command` | standalone | redis | 8.10.0 | — | RESP2 |
| `sdiffcard missing first key returns 0` | standalone | redis | 8.10.0 | — | RESP2 |
| `sdiffcard with LIMIT 3 sets and empty diff` | standalone | redis | 8.10.0 | — | RESP2 |
| `sdiffcard wrongtype error` | standalone | redis | 8.10.0 | — | RESP2 |
| `sunioncard and sdiffcard with LIMIT cluster` | cluster | redis | 8.10.0 | — | RESP2 |
| `sunioncard command` | cluster | redis | 8.10.0 | — | RESP2 |
| `sunioncard command` | standalone | redis | 8.10.0 | — | RESP2 |
| `sunioncard missing keys returns 0` | standalone | redis | 8.10.0 | — | RESP2 |
| `sunioncard single key disjoint sets and wrongtype` | standalone | redis | 8.10.0 | — | RESP2 |
| `sunioncard with LIMIT and APPROX` | standalone | redis | 8.10.0 | — | RESP2 |
| `saddex EXAT and PXAT absolute member expiration` | both | redis | 8.12.0 | — | RESP2 |
| `saddex KEEPTTL preserves existing member TTL` | both | redis | 8.12.0 | — | RESP2 |
| `saddex MNX all-or-nothing only succeeds when none of the members exist` | both | redis | 8.12.0 | — | RESP2 |
| `saddex MXX all-or-nothing only succeeds when all members exist` | both | redis | 8.12.0 | — | RESP2 |
| `saddex basic EX and PX sets member TTLs` | both | redis | 8.12.0 | — | RESP2 |
| `saddex wrongtype and mutually exclusive option errors` | both | redis | 8.12.0 | — | RESP2 |
| `sexpire 0 deletes member immediately` | both | redis | 8.12.0 | — | RESP2 |
| `sexpire NX XX GT LT` | both | redis | 8.12.0 | — | RESP2 |
| `sexpire and sttl commands` | both | redis | 8.12.0 | — | RESP2 |
| `sexpire last member immediate expiry deletes set key` | both | redis | 8.12.0 | — | RESP2 |
| `sexpire missing key returns -2 per member` | both | redis | 8.12.0 | — | RESP2 |
| `sexpire mixed existing and missing members returns 1 and -2` | both | redis | 8.12.0 | — | RESP2 |
| `sexpire spexpire sttl spttl sexpiretime spexpiretime wrongtype errors` | both | redis | 8.12.0 | — | RESP2 |
| `sexpireat and sexpiretime commands` | both | redis | 8.12.0 | — | RESP2 |
| `sexpireat past timestamp deletes member immediately (redis 8.12)` | both | redis | 8.12.0 | — | RESP2 |
| `spersist missing key returns -2` | both | redis | 8.12.0 | — | RESP2 |
| `spersist returns -1 on persistent 1 on expiring and -2 on missing member` | both | redis | 8.12.0 | — | RESP2 |
| `spexpire GT and LT conditions on set members` | both | redis | 8.12.0 | — | RESP2 |
| `spexpire missing key returns -2` | both | redis | 8.12.0 | — | RESP2 |
| `spexpire spttl and spersist commands` | both | redis | 8.12.0 | — | RESP2 |
| `spexpireat and spexpiretime` | both | redis | 8.12.0 | — | RESP2 |
| `sismember XX on intset encoding (valkey 9.2)` | both | valkey | — | 9.2.0 | RESP2 |
| `sismember XX wrongtype error (valkey)` | both | valkey | — | 9.2.0 | RESP2 |
| `sismember with XX option` | both | valkey | — | 9.2.0 | RESP2 |

### Sorted Set (250 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `zrangebyscore command` | both | both | 1.0.5 | 1.0.5 | RESP2 |
| `zrangebyscore invalid float min error` | both | both | 1.0.5 | 1.0.5 | RESP2 |
| `zrangebyscore with LIMIT` | both | both | 1.0.5 | 1.0.5 | RESP2 |
| `arity error zadd missing member` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `arity error zscore missing member` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `ttl preserved after zadd zincrby zrem` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zadd NaN score rejected error` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zadd command` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zcard command` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zcard missing key returns 0` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zincrby command` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zincrby missing key negative and NaN error` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zincrby on +inf + -inf produces NaN error` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zincrby zero creates member with score 0` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zrange command` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zrange missing key returns empty without XX` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zrange with WITHSCORES` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zrem command` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zremrangebyscore command` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zremrangebyscore deletes key when all removed` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zremrangebyscore empty range removes 0` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zremrangebyscore inclusive and exclusive` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zrevrange command` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zrevrange with WITHSCORES` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zrevrange with scores` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zscore command` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zset wrongtype errors` | both | both | 1.2.0 | 1.2.0 | RESP2 |
| `zcount command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `zcount inclusive exclusive and inf` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `zcount min > max returns 0` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `zcount missing key returns 0` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `zinterstore AGGREGATE MIN MAX cluster` | cluster | both | 2.0.0 | 2.0.0 | RESP2 |
| `zinterstore AGGREGATE SUM default` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `zinterstore cluster with WEIGHTS` | cluster | both | 2.0.0 | 2.0.0 | RESP2 |
| `zinterstore command` | cluster | both | 2.0.0 | 2.0.0 | RESP2 |
| `zinterstore command` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `zinterstore deletes dest when intersection empty` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `zinterstore with AGGREGATE` | cluster | both | 2.0.0 | 2.0.0 | RESP2 |
| `zinterstore with AGGREGATE` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `zinterstore with WEIGHTS` | cluster | both | 2.0.0 | 2.0.0 | RESP2 |
| `zinterstore with WEIGHTS` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `zinterstore with WEIGHTS and AGGREGATE SUM MIN MAX` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `zrangebyscore with WITHSCORES` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `zrank command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `zremrangebyrank command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `zremrangebyrank deletes key when all removed` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `zremrangebyrank negative indices` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `zremrangebyrank out of range removes 0` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `zrevrank command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `zunionstore WEIGHTS cluster` | cluster | both | 2.0.0 | 2.0.0 | RESP2 |
| `zunionstore cluster with AGGREGATE MAX` | cluster | both | 2.0.0 | 2.0.0 | RESP2 |
| `zunionstore command` | cluster | both | 2.0.0 | 2.0.0 | RESP2 |
| `zunionstore command` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `zunionstore with WEIGHTS and AGGREGATE` | cluster | both | 2.0.0 | 2.0.0 | RESP2 |
| `zunionstore with WEIGHTS and AGGREGATE` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `zunionstore with WEIGHTS and AGGREGATE SUM MIN MAX` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `zunionstore with single source copies zset` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `zrangebyscore and zrevrangebyscore with LIMIT` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `zrangebyscore exclusive -inf and +inf bounds` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `zrevrangebyscore command` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `zrevrangebyscore with LIMIT` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `zrevrangebyscore with WITHSCORES` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `zadd basic float negative and +/-inf scores` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `zadd equal scores ordered lexicographically` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `zadd long member triggers skiplist cleanly` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `zadd negative scores ordering` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `zadd with multiple elements` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `zrank and zrevrank tie-breaking on equal scores` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `zrem deletes key when last member removed` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `zrem missing key returns 0` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `zrem with multiple elements` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `zset binary member add score rank` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `zset utf8 members score rank range` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `ttl cleared on destination overwrite by zunionstore` | standalone | both | 2.6.12 | 2.6.12 | RESP2 |
| `zscan basic and MATCH` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `zscan command` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `zscan missing key` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `zscan with MATCH and COUNT` | both | both | 2.8.0 | 2.8.0 | RESP2 |
| `zlexcount command` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `zlexcount inclusive exclusive and unbounded` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `zlexcount missing key returns 0` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `zrangebylex and zrevrangebylex with LIMIT` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `zrangebylex command` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `zrangebylex invalid prefix error` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `zrangebylex with LIMIT` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `zremrangebylex command` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `zremrangebylex deletes key when all removed` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `zremrangebylex empty range removes 0` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `zremrangebylex exclusive bounds` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `zrevrangebylex command` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `zrevrangebylex with LIMIT` | both | both | 2.8.9 | 2.8.9 | RESP2 |
| `zadd CH returns added plus changed count` | both | both | 3.0.2 | 3.0.2 | RESP2 |
| `zadd INCR multiple members error` | both | both | 3.0.2 | 3.0.2 | RESP2 |
| `zadd INCR negative decrements score` | both | both | 3.0.2 | 3.0.2 | RESP2 |
| `zadd INCR with NX and XX` | both | both | 3.0.2 | 3.0.2 | RESP2 |
| `zadd NX XX CH combinations` | both | both | 3.0.2 | 3.0.2 | RESP2 |
| `zadd NX ignores existing member score update` | both | both | 3.0.2 | 3.0.2 | RESP2 |
| `zadd NX with XX conflict error` | both | both | 3.0.2 | 3.0.2 | RESP2 |
| `zadd XX ignores new member insertion` | both | both | 3.0.2 | 3.0.2 | RESP2 |
| `zadd with XX / NX / CH / INCR` | both | both | 3.0.2 | 3.0.2 | RESP2 |
| `bzpopmax command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `bzpopmin and bzpopmax immediate` | cluster | both | 5.0.0 | 5.0.0 | RESP2 |
| `bzpopmin and bzpopmax immediate` | standalone | both | 5.0.0 | 5.0.0 | RESP2 |
| `bzpopmin command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `zpopmax command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `zpopmax count 0 returns empty and keeps key` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `zpopmax last member deletes sorted set key` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `zpopmax tie-breaking pops lexicographically largest` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `zpopmax with COUNT` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `zpopmin and zpopmax on missing key and count` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `zpopmin command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `zpopmin count 0 returns empty and keeps key` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `zpopmin last member deletes sorted set key` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `zpopmin tie-breaking pops lexicographically smallest` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `zpopmin with COUNT` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `bzpopmax with double timeout` | both | both | 6.0.0 | 6.0.0 | RESP2 |
| `bzpopmin with double timeout` | both | both | 6.0.0 | 6.0.0 | RESP2 |
| `zadd GT INCR ignores negative increment` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zadd GT and LT with CH` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zadd GT does not lower existing score` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zadd GT inserts new member unless XX set` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zadd GT with LT conflict error` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zadd GT with NX conflict error` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zadd LT INCR ignores positive increment` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zadd LT does not raise existing score` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zadd LT with NX conflict error` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zadd LT with XX skips new member` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zadd with GT / LT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zdiff 3 sets cluster` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zdiff 3 sorted sets` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zdiff and zdiffstore with WITHSCORES` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zdiff and zdiffstore with WITHSCORES` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zdiff command` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zdiff command` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zdiff missing first key returns empty` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zdiffstore command` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zdiffstore command` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zdiffstore deletes dest when diff empty` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zdiffstore with single source copies zset` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zinter WEIGHTS and AGGREGATE MIN MAX` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zinter WEIGHTS and AGGREGATE MIN MAX` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zinter WITHSCORES` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zinter WITHSCORES` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zinter command` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zinter command` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zinter with AGGREGATE` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zinter with AGGREGATE` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zinter with WEIGHTS` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zinter with WEIGHTS` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zinter with negative weights and zero weight` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zmscore command` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrandmember command` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrandmember missing 0 pos neg WITHSCORES` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrandmember positive count unique with scores` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrandmember with COUNT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrandmember with WITHSCORES` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrange BYLEX REV` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrange BYLEX REV LIMIT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrange BYLEX inclusive and exclusive` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrange BYLEX with LIMIT 0 returns empty` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrange BYSCORE LIMIT with negative count returns all remaining` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrange BYSCORE REV LIMIT WITHSCORES` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrange BYSCORE REV with swapped bounds returns empty` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrange BYSCORE exclusive bounds with REV` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrange BYSCORE with exclusive bounds and LIMIT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrange REV by index` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrange with BYSCORE / BYLEX` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrange with LIMIT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrange with REV` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrangestore BYLEX` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrangestore BYLEX` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrangestore BYSCORE REV LIMIT` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrangestore BYSCORE REV LIMIT` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrangestore REV LIMIT cluster` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrangestore REV preserves scores in dest zset` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrangestore command` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrangestore command` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrangestore empty result deletes existing destination` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrangestore overwrites existing different type` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrangestore with BYSCORE / BYLEX` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrangestore with BYSCORE / BYLEX` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrangestore with LIMIT` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrangestore with LIMIT` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrangestore with REV` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zrangestore with REV` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zscore and zmscore missing key and members` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zset 20 members ordering and ranks` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `zunion WEIGHTS and AGGREGATE MIN MAX` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zunion WEIGHTS and AGGREGATE MIN MAX` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zunion command` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zunion command` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zunion with WEIGHTS and AGGREGATE` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zunion with WEIGHTS and AGGREGATE` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zunion with WITHSCORES` | cluster | both | 6.2.0 | 6.2.0 | RESP2 |
| `zunion with WITHSCORES` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `zunion with missing key` | standalone | both | 6.2.0 | 6.2.0 | RESP2 |
| `bzmpop command` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `bzmpop command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `bzmpop immediate MIN and MAX` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `bzmpop with COUNT` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `bzmpop with COUNT` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `zadd negative zero score normalizes to 0` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `zintercard cluster with LIMIT` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `zintercard command` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `zintercard command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `zintercard with LIMIT` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `zintercard with LIMIT` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `zintercard with missing key and LIMIT` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `zmpop MAX skips empty key` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `zmpop MAX skips empty key` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `zmpop MIN single without count` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `zmpop all empty returns nil` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `zmpop command` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `zmpop last member deletes sorted set key` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `zmpop with COUNT` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `zrank and zrevrank missing and WITHSCORE` | both | both | 7.2.0 | 7.2.0 | RESP2 |
| `zrank with WITHSCORE` | both | both | 7.2.0 | 7.2.0 | RESP2 |
| `zrevrank with WITHSCORE` | both | both | 7.2.0 | 7.2.0 | RESP2 |
| `zscan with MATCH and NOSCORES (valkey 8.0)` | both | valkey | — | 8.0.0 | RESP2 |
| `zscan with NOSCORES option` | both | valkey | — | 8.0.0 | RESP2 |
| `zinter and zunion AGGREGATE COUNT cluster` | cluster | redis | 8.8.0 | — | RESP2 |
| `zinter with AGGREGATE COUNT` | standalone | redis | 8.8.0 | — | RESP2 |
| `zinterstore and zunionstore with AGGREGATE COUNT` | standalone | redis | 8.8.0 | — | RESP2 |
| `zunion AGGREGATE COUNT with 3 sorted sets and WITHSCORES` | standalone | redis | 8.8.0 | — | RESP2 |
| `zunion with AGGREGATE COUNT` | standalone | redis | 8.8.0 | — | RESP2 |
| `bzmove immediate` | standalone | redis | 8.12.0 | — | RESP2 |
| `bzmove immediate MAX with COUNT and auto-delete empty source` | standalone | redis | 8.12.0 | — | RESP2 |
| `bzmove immediate cluster hash-tag keys` | cluster | redis | 8.12.0 | — | RESP2 |
| `bzmove wrongtype returns error` | standalone | redis | 8.12.0 | — | RESP2 |
| `zmove BYSCORE cluster hash-tag keys` | cluster | redis | 8.12.0 | — | RESP2 |
| `zmove BYSCORE inclusive and exclusive bounds` | standalone | redis | 8.12.0 | — | RESP2 |
| `zmove BYSCORE with COUNT and -inf +inf` | standalone | redis | 8.12.0 | — | RESP2 |
| `zmove MAX and empty source` | standalone | redis | 8.12.0 | — | RESP2 |
| `zmove command` | cluster | redis | 8.12.0 | — | RESP2 |
| `zmove command` | standalone | redis | 8.12.0 | — | RESP2 |
| `zmove overwrites destination score and auto-deletes empty source` | standalone | redis | 8.12.0 | — | RESP2 |
| `zmove source equals destination returns nil and preserves members` | standalone | redis | 8.12.0 | — | RESP2 |
| `zmove wrongtype and missing source returns nil` | standalone | redis | 8.12.0 | — | RESP2 |
| `zmovemember NX and XX` | standalone | redis | 8.12.0 | — | RESP2 |
| `zmovemember XX moves only members present in dest` | standalone | redis | 8.12.0 | — | RESP2 |
| `zmovemember cluster hash-tag keys with NX` | cluster | redis | 8.12.0 | — | RESP2 |
| `zmovemember command` | standalone | redis | 8.12.0 | — | RESP2 |
| `zmovemember multi-member partial missing and empty source cleanup` | standalone | redis | 8.12.0 | — | RESP2 |
| `zmovemember wrongtype and missing source returns nil` | standalone | redis | 8.12.0 | — | RESP2 |
| `zcount bare paren score rejected error (valkey 9.2)` | both | valkey | — | 9.2.0 | RESP2 |
| `zrange BYLEX XX on missing vs existing (valkey 9.2)` | both | valkey | — | 9.2.0 | RESP2 |
| `zrange BYSCORE XX on missing vs existing (valkey 9.2)` | both | valkey | — | 9.2.0 | RESP2 |
| `zrange REV XX on missing vs existing (valkey 9.2)` | both | valkey | — | 9.2.0 | RESP2 |
| `zrange with XX option` | both | valkey | — | 9.2.0 | RESP2 |
| `zrangebyscore zrevrangebyscore zrangebylex zrevrangebylex zrevrange with XX` | both | valkey | — | 9.2.0 | RESP2 |

### Stream (129 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `arity error xadd odd field args` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `stream binary field and value` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `stream utf8 fields and values` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `stream wrongtype errors` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `stream xclaim with TIME sets absolute idle baseline` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `stream xinfo consumers tracks multiple consumers` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `ttl preserved after xadd and xdel` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xack acknowledges pending entries and ignores already acked` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xack command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xack missing group returns 0` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xadd MAXLEN approximate trimming` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xadd MAXLEN exact trimming` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xadd auto-generated id format` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xadd command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xadd explicit id equal to last rejected` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xadd explicit id monotonic check error` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xadd id 0-0 rejected error` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xadd millisecond-only id auto appends -0` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xadd multiple field-value pairs` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xclaim FORCE claims unpending existing entry` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xclaim IDLE threshold skips recently delivered entry` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xclaim RETRYCOUNT updates delivery count` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xclaim command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xclaim transfers ownership and JUSTID` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xdel command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xdel existing and missing ids` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xdel last entry keeps empty stream key alive` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xdel middle entry keeps last-generated-id` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xdel missing stream returns 0` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xgroup create at $ skips existing entries` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xgroup create at explicit id starts after it` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xgroup create command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xgroup create duplicate raises BUSYGROUP` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xgroup create with MKSTREAM` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xgroup create without MKSTREAM on missing key raises error` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xgroup delconsumer command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xgroup delconsumer returns pending count removed` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xgroup destroy command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xgroup destroy existing and missing group` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xgroup multiple independent groups on same stream` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xgroup setid command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xgroup setid rewinds group delivery cursor` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xinfo groups basic fields` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xinfo stream basic fields` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xinfo stream on missing key raises error` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xlen command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xlen on missing key returns 0` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xpending command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xpending summary and range form` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xrange command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xrange invalid stream id error` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xrange missing stream returns empty` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xrange single exact entry` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xread 2 streams cluster` | cluster | both | 5.0.0 | 5.0.0 | RESP2 |
| `xread command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xread multiple streams` | cluster | both | 5.0.0 | 5.0.0 | RESP2 |
| `xread multiple streams` | standalone | both | 5.0.0 | 5.0.0 | RESP2 |
| `xread multiple streams where one has no new entries` | standalone | both | 5.0.0 | 5.0.0 | RESP2 |
| `xread no new entries returns nil` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xread single stream with COUNT` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xreadgroup NOGROUP error on missing group` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xreadgroup command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xreadgroup multiple consumers share stream entries` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xreadgroup reading own pending entries with id 0` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xreadgroup with COUNT limits returned entries` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xreadgroup with NOACK does not add to pending` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xrevrange command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xrevrange single exact entry` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xsetid smaller id than last rejected error` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xsetid updates last-generated-id` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xtrim MAXLEN 0 empties stream but keeps key` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xtrim MAXLEN exact returns deleted count` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xtrim command` | both | both | 5.0.0 | 5.0.0 | RESP2 |
| `xinfo stream FULL` | both | both | 6.0.0 | 6.0.0 | RESP2 |
| `xadd MAXLEN with LIMIT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `xadd MINID exact trimming` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `xadd NOMKSTREAM appends to existing stream` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `xadd NOMKSTREAM does not create missing stream` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `xadd with NOMKSTREAM/MINID/LIMIT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `xgroup createconsumer command` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `xgroup createconsumer idempotent second call returns 0` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `xpending with IDLE filter` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `xrange with COUNT and exclusive bounds` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `xrevrange command with EXCLUSIVE RANGES` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `xrevrange with COUNT and exclusive bounds` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `xtrim MINID approximate` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `xtrim MINID exact returns deleted count` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `xtrim command with MINID/LIMIT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `stream xautoclaim returns next cursor and empty deleted list` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `xadd partial auto sequence id` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `xadd with EXPLICIT ID` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `xautoclaim transfers idle entries` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `xautoclaim with JUSTID` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `xgroup create with ENTRIESREAD` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `xgroup setid with ENTRIESREAD` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `xinfo groups reports lag and entries-read` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `xsetid with ENTRIESADDED and MAXDELETEDID` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `xinfo consumers inactive field` | both | both | 7.2.0 | 7.2.0 | RESP2 |
| `xackdel KEEPREF DELREF and ACKED return status codes` | both | redis | 8.2.0 | — | RESP2 |
| `xackdel KEEPREF acks and deletes from stream` | both | both | 8.2.0 | 9.2.0 | RESP2 |
| `xackdel missing group returns -1 per id` | both | both | 8.2.0 | 9.2.0 | RESP2 |
| `xackdel mixed existing and missing ids` | both | both | 8.2.0 | 9.2.0 | RESP2 |
| `xackdel with DELREF and ACKED` | both | both | 8.2.0 | 9.2.0 | RESP2 |
| `xadd with KEEPREF and DELREF trim` | both | redis | 8.2.0 | — | RESP2 |
| `xdelex ACKED does not delete unacked pending entry` | both | both | 8.2.0 | 9.2.0 | RESP2 |
| `xdelex DELREF removes entry from stream and PEL` | both | both | 8.2.0 | 9.2.0 | RESP2 |
| `xdelex KEEPREF DELREF and ACKED return status codes` | both | redis | 8.2.0 | — | RESP2 |
| `xdelex and xackdel cluster` | cluster | both | 8.2.0 | 9.2.0 | RESP2 |
| `xdelex last entry keeps empty stream key alive` | both | both | 8.2.0 | 9.2.0 | RESP2 |
| `xdelex missing stream returns -1 per id` | both | both | 8.2.0 | 9.2.0 | RESP2 |
| `xdelex with KEEPREF and DELREF` | both | both | 8.2.0 | 9.2.0 | RESP2 |
| `xtrim ACKED preserves unacknowledged entries` | both | redis | 8.2.0 | — | RESP2 |
| `xtrim with DELREF` | both | redis | 8.2.0 | — | RESP2 |
| `xreadgroup CLAIM delivers idle pending entry before new entries` | both | redis | 8.4.0 | — | RESP2 |
| `xreadgroup with CLAIM option` | both | redis | 8.4.0 | — | RESP2 |
| `xadd IDMP deduplicates same producer+id and rejects explicit stream ID` | both | redis | 8.6.0 | — | RESP2 |
| `xadd IDMPAUTO deduplicates identical payload for same producer` | both | redis | 8.6.0 | — | RESP2 |
| `xadd with IDMP idempotency` | both | redis | 8.6.0 | — | RESP2 |
| `xadd with IDMPAUTO idempotency` | both | redis | 8.6.0 | — | RESP2 |
| `xcfgset command` | both | redis | 8.6.0 | — | RESP2 |
| `xcfgset updates IDMP-DURATION and IDMP-MAXSIZE visible in xinfo stream` | both | redis | 8.6.0 | — | RESP2 |
| `xnack FAIL releases pending entry and increments delivery count` | both | redis | 8.8.0 | — | RESP2 |
| `xnack FATAL marks entry permanently nacked in stream full info` | both | redis | 8.8.0 | — | RESP2 |
| `xnack SILENT releases pending entry for re-delivery with delivery count 0` | both | redis | 8.8.0 | — | RESP2 |
| `xnack on missing stream or missing group returns NOGROUP error` | both | redis | 8.8.0 | — | RESP2 |
| `xnack with RETRYCOUNT and FORCE options` | both | redis | 8.8.0 | — | RESP2 |
| `xread MAXCOUNT caps total entries across multiple streams` | standalone | redis | 8.10.0 | — | RESP2 |
| `xread MAXSIZE limits response payload size` | both | redis | 8.10.0 | — | RESP2 |
| `xreadgroup MAXCOUNT and MAXSIZE cap consumer deliveries` | both | redis | 8.10.0 | — | RESP2 |

### String (267 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `arity error get extra arg` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `arity error get missing arg` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `arity error set missing value` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `decr command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `decr int64 min underflow error` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `decr on missing key initializes to -1` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `decr positive number crossing zero` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `decrby command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `decrby int64 boundary near min` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `decrby non-integer decrement rejected` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `decrby positive negative and zero` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `decrby underflow error` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `get command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `get missing key returns nil` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `getset command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `getset on existing key` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `getset on missing key` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `getset wrongtype error` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `incr command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `incr empty string rejected` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `incr float string rejected` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `incr int64 max overflow error` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `incr leading whitespace string rejected` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `incr negative number crossing zero` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `incr non-integer error semantics` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `incr on missing key initializes to 1` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `incr trailing whitespace string rejected` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `incrby command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `incrby int64 boundary near max` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `incrby non-integer increment rejected` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `incrby overflow error` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `incrby positive negative and zero` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `mget command` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `mget command` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `mget with mixed existing missing and wrongtype` | cluster | both | 1.0.0 | 1.0.0 | RESP2 |
| `mget with mixed existing missing and wrongtype` | standalone | both | 1.0.0 | 1.0.0 | RESP2 |
| `set and get command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `set command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `set overwrites different data type` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `set overwrites existing value` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `setnx command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `setnx new and existing` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `substr command` | both | both | 1.0.0 | 1.0.0 | RESP2 |
| `mget 6 keys mixed present and absent` | cluster | both | 1.0.1 | 1.0.1 | RESP2 |
| `mget 6 keys mixed present and absent` | standalone | both | 1.0.1 | 1.0.1 | RESP2 |
| `mset command` | cluster | both | 1.0.1 | 1.0.1 | RESP2 |
| `mset command` | standalone | both | 1.0.1 | 1.0.1 | RESP2 |
| `mset duplicate key last write wins` | both | both | 1.0.1 | 1.0.1 | RESP2 |
| `mset odd arguments arity error` | both | both | 1.0.1 | 1.0.1 | RESP2 |
| `mset overwrites multiple keys` | cluster | both | 1.0.1 | 1.0.1 | RESP2 |
| `mset overwrites multiple keys` | standalone | both | 1.0.1 | 1.0.1 | RESP2 |
| `msetnx all new keys succeeds` | cluster | both | 1.0.1 | 1.0.1 | RESP2 |
| `msetnx all new keys succeeds` | standalone | both | 1.0.1 | 1.0.1 | RESP2 |
| `msetnx atomic rollback on conflict` | cluster | both | 1.0.1 | 1.0.1 | RESP2 |
| `msetnx atomic rollback on conflict` | standalone | both | 1.0.1 | 1.0.1 | RESP2 |
| `msetnx command` | cluster | both | 1.0.1 | 1.0.1 | RESP2 |
| `msetnx command` | standalone | both | 1.0.1 | 1.0.1 | RESP2 |
| `append command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `append empty string on missing key` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `append on integer-encoded string converts to raw` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `append to missing key creates string` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `append wrongtype error` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `setex command` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `setex sets value and ttl` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `setex zero seconds error` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `string append preserves null bytes` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `substr basic and negative` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `substr negative start past beginning clamps to 0` | both | both | 2.0.0 | 2.0.0 | RESP2 |
| `getbit reads bits of ascii string` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `set empty string value` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `setbit interoperates with string get` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `setrange command` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `setrange negative offset error` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `setrange on integer-encoded string` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `setrange overwrites middle` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `setrange zero padding beyond length` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `string setrange empty replacement does not create missing key` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `string setrange empty replacement on existing key is no-op` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `string setrange into empty key pads with zero bytes` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `string utf8 multibyte byte-length semantics` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `strlen command` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `strlen on integer-encoded string` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `strlen on missing key returns 0` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `strlen wrongtype error` | both | both | 2.2.0 | 2.2.0 | RESP2 |
| `getrange command` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `getrange on integer-encoded string` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `getrange on missing key returns empty` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `getrange positive negative and oob indices` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `string binary null byte preservation` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `string getrange negative start before beginning clamps to 0` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `string getrange start past end returns empty` | both | both | 2.4.0 | 2.4.0 | RESP2 |
| `incrbyfloat NaN rejected` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `incrbyfloat command` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `incrbyfloat inf error` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `incrbyfloat negative infinity rejected` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `incrbyfloat negative zero normalizes to 0` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `incrbyfloat non-float error` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `incrbyfloat on missing and negative` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `incrbyfloat precision with small decimals` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `incrbyfloat scientific notation` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `incrbyfloat strips trailing zeros` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `psetex command` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `psetex negative ms error` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `psetex sets value and pttl` | both | both | 2.6.0 | 2.6.0 | RESP2 |
| `getset clears previous ttl` | both | both | 2.6.12 | 2.6.12 | RESP2 |
| `set EX with PX conflict error` | both | both | 2.6.12 | 2.6.12 | RESP2 |
| `set clears previous ttl` | both | both | 2.6.12 | 2.6.12 | RESP2 |
| `set with EX / PX` | both | both | 2.6.12 | 2.6.12 | RESP2 |
| `set with EX and NX on existing key` | both | both | 2.6.12 | 2.6.12 | RESP2 |
| `set with EX and NX on new key` | both | both | 2.6.12 | 2.6.12 | RESP2 |
| `set with NX / XX` | both | both | 2.6.12 | 2.6.12 | RESP2 |
| `set with NX and XX conflict raises syntax error` | both | both | 2.6.12 | 2.6.12 | RESP2 |
| `set with PX and XX on existing key` | both | both | 2.6.12 | 2.6.12 | RESP2 |
| `set with PX and XX on missing key` | both | both | 2.6.12 | 2.6.12 | RESP2 |
| `set with negative PX raises error` | both | both | 2.6.12 | 2.6.12 | RESP2 |
| `set with zero EX raises error` | both | both | 2.6.12 | 2.6.12 | RESP2 |
| `ttl preserved after append` | both | both | 2.6.12 | 2.6.12 | RESP2 |
| `ttl preserved after incr and decr` | both | both | 2.6.12 | 2.6.12 | RESP2 |
| `ttl preserved after incrbyfloat` | both | both | 2.6.12 | 2.6.12 | RESP2 |
| `ttl preserved after setrange` | both | both | 2.6.12 | 2.6.12 | RESP2 |
| `set KEEPTTL on persistent key stays persistent` | both | both | 6.0.0 | 6.0.0 | RESP2 |
| `set KEEPTTL with EX conflict error` | both | both | 6.0.0 | 6.0.0 | RESP2 |
| `set XX KEEPTTL updates value preserving ttl` | both | both | 6.0.0 | 6.0.0 | RESP2 |
| `set with KEEPTTL` | both | both | 6.0.0 | 6.0.0 | RESP2 |
| `set with KEEPTTL preserves expiry` | both | both | 6.0.0 | 6.0.0 | RESP2 |
| `getdel command` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `getdel deletes and returns value` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `getdel on key with ttl returns value and deletes` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `getdel on missing key` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `getdel wrongtype error` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `getex PERSIST on persistent key stays -1` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `getex command` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `getex invalid zero EX error` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `getex on missing key` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `getex with EX` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `getex with EXAT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `getex with PERSIST` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `getex with PX` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `getex with PXAT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `getex without options returns value without changing ttl` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `set EXAT past timestamp deletes existing key` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `set GET EX updates value and sets ttl` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `set GET KEEPTTL returns old value and keeps ttl` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `set GET PX updates value and sets pttl` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `set PXAT past timestamp deletes existing key` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `set XX GET EX on existing key returns old and sets ttl` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `set with EXAT / PXAT` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `set with GET` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `set with GET on missing key returns nil` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `set with GET on wrong type raises WRONGTYPE` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `set with GET returns old value` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `set with XX and GET on existing key` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `set with XX and GET on missing key` | both | both | 6.2.0 | 6.2.0 | RESP2 |
| `lcs command` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `lcs command` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `lcs disjoint strings cluster` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `lcs disjoint strings returns empty and 0 len` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `lcs identical strings` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `lcs identical strings cluster` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `lcs missing keys returns empty` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `lcs missing keys returns empty` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `lcs with IDX` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `lcs with IDX` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `lcs with IDX and MINMATCHLEN and WITHMATCHLEN` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `lcs with LEN` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `lcs with LEN` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `lcs with MINMATCHLEN` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `lcs with MINMATCHLEN` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `lcs with WITHMATCHLEN` | cluster | both | 7.0.0 | 7.0.0 | RESP2 |
| `lcs with WITHMATCHLEN` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `lcs wrongtype error` | standalone | both | 7.0.0 | 7.0.0 | RESP2 |
| `set NX EXAT on new and existing key` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `set NX GET EX on new key returns nil and sets ttl` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `set NX PXAT on new and existing key` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `set XX EXAT on missing vs existing key` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `set with EXAT sets absolute expiry` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `set with NX and GET` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `set with NX and GET on existing key returns old value` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `set with PXAT sets absolute ms expiry` | both | both | 7.0.0 | 7.0.0 | RESP2 |
| `delex IFEQ IFNE cluster` | cluster | both | 8.4.0 | 9.2.0 | RESP2 |
| `delex IFEQ deletes only on exact value match` | both | redis | 8.4.0 | — | RESP2 |
| `delex IFEQ empty string deletes key` | both | both | 8.4.0 | 9.2.0 | RESP2 |
| `delex IFEQ match deletes key` | both | both | 8.4.0 | 9.2.0 | RESP2 |
| `delex IFEQ mismatch preserves key` | both | both | 8.4.0 | 9.2.0 | RESP2 |
| `delex IFNE deletes only when value differs` | both | redis | 8.4.0 | — | RESP2 |
| `delex IFNE match deletes key` | both | both | 8.4.0 | 9.2.0 | RESP2 |
| `delex IFNE mismatch preserves key` | both | both | 8.4.0 | 9.2.0 | RESP2 |
| `delex missing key returns 0` | both | both | 8.4.0 | 9.2.0 | RESP2 |
| `delex with IFDEQ and IFDNE` | both | redis | 8.4.0 | — | RESP2 |
| `delex with IFEQ and IFNE` | both | both | 8.4.0 | 9.2.0 | RESP2 |
| `delex wrongtype and arity errors` | both | redis | 8.4.0 | — | RESP2 |
| `delex wrongtype error` | both | both | 8.4.0 | 9.2.0 | RESP2 |
| `digest command` | both | redis | 8.4.0 | — | RESP2 |
| `digest deterministic for equal values` | standalone | redis | 8.4.0 | — | RESP2 |
| `digest empty string missing key mutation and wrongtype` | both | redis | 8.4.0 | — | RESP2 |
| `msetex NX XX and KEEPTTL atomicity` | standalone | redis | 8.4.0 | — | RESP2 |
| `msetex NX with all new keys succeeds` | standalone | both | 8.4.0 | 9.1.0 | RESP2 |
| `msetex NX+XX conflict error` | both | both | 8.4.0 | 9.1.0 | RESP2 |
| `msetex PX sets millisecond expiry on all keys` | standalone | both | 8.4.0 | 9.1.0 | RESP2 |
| `msetex PXAT sets absolute ms expiry on all keys` | standalone | both | 8.4.0 | 9.1.0 | RESP2 |
| `msetex XX fails when one key missing` | standalone | both | 8.4.0 | 9.1.0 | RESP2 |
| `msetex basic with EX` | cluster | both | 8.4.0 | 9.1.0 | RESP2 |
| `msetex basic with EX` | standalone | both | 8.4.0 | 9.1.0 | RESP2 |
| `msetex cluster KEEPTTL` | cluster | both | 8.4.0 | 9.1.0 | RESP2 |
| `msetex cluster PX` | cluster | both | 8.4.0 | 9.1.0 | RESP2 |
| `msetex cluster hash-tag keys with PX` | cluster | redis | 8.4.0 | — | RESP2 |
| `msetex with EXAT` | cluster | both | 8.4.0 | 9.1.0 | RESP2 |
| `msetex with EXAT` | standalone | both | 8.4.0 | 9.1.0 | RESP2 |
| `msetex with KEEPTTL preserves existing ttl` | standalone | both | 8.4.0 | 9.1.0 | RESP2 |
| `msetex with NX and XX` | cluster | both | 8.4.0 | 9.1.0 | RESP2 |
| `msetex with NX and XX` | standalone | both | 8.4.0 | 9.1.0 | RESP2 |
| `set IFDEQ matches xxHash3 digest from DIGEST` | both | redis | 8.4.0 | — | RESP2 |
| `set IFEQ and IFNE with GET and EX` | both | redis | 8.4.0 | — | RESP2 |
| `set IFEQ cluster` | cluster | both | 8.4.0 | 8.1.0 | RESP2 |
| `set IFEQ empty string value match` | both | both | 8.4.0 | 8.1.0 | RESP2 |
| `set IFEQ mismatch preserves value and ttl` | both | both | 8.4.0 | 8.1.0 | RESP2 |
| `set IFEQ on missing key does not create key` | both | redis | 8.4.0 | — | RESP2 |
| `set IFEQ with KEEPTTL` | both | both | 8.4.0 | 8.1.0 | RESP2 |
| `set IFEQ with PX` | both | both | 8.4.0 | 8.1.0 | RESP2 |
| `set IFNE cluster` | cluster | both | 8.4.0 | 9.2.0 | RESP2 |
| `set IFNE empty string value mismatch` | both | both | 8.4.0 | 9.2.0 | RESP2 |
| `set IFNE match updates value` | both | both | 8.4.0 | 9.2.0 | RESP2 |
| `set IFNE mismatch preserves value` | both | both | 8.4.0 | 9.2.0 | RESP2 |
| `set with IFDNE condition` | both | redis | 8.4.0 | — | RESP2 |
| `set with IFEQ and EX` | both | both | 8.4.0 | 8.1.0 | RESP2 |
| `set with IFEQ and GET returns old value` | both | both | 8.4.0 | 8.1.0 | RESP2 |
| `set with IFEQ condition` | both | both | 8.4.0 | 8.1.0 | RESP2 |
| `set with IFEQ on missing key does not set` | both | both | 8.4.0 | 8.1.0 | RESP2 |
| `set with IFNE and EX` | both | both | 8.4.0 | 9.2.0 | RESP2 |
| `set with IFNE and GET on match skips update` | both | both | 8.4.0 | 9.2.0 | RESP2 |
| `set with IFNE condition` | both | both | 8.4.0 | 9.2.0 | RESP2 |
| `set with IFNE on missing key sets value` | both | both | 8.4.0 | 9.2.0 | RESP2 |
| `increx 64-bit integer max boundary rejects overflow with delta 0` | both | redis | 8.8.0 | — | RESP2 |
| `increx BYFLOAT positive and negative increments` | both | redis | 8.8.0 | — | RESP2 |
| `increx BYFLOAT with LBOUND UBOUND SATURATE` | both | both | 8.8.0 | 9.2.0 | RESP2 |
| `increx BYFLOAT with UBOUND LBOUND and SATURATE` | both | redis | 8.8.0 | — | RESP2 |
| `increx BYINT positive negative and zero increments` | both | redis | 8.8.0 | — | RESP2 |
| `increx ENX sets TTL only when key has no existing expiration` | both | redis | 8.8.0 | — | RESP2 |
| `increx ENX sets ttl on persistent key then keeps it` | both | both | 8.8.0 | 9.2.0 | RESP2 |
| `increx EX and PX set expiration time` | both | redis | 8.8.0 | — | RESP2 |
| `increx EXAT and PXAT set absolute expiration` | both | redis | 8.8.0 | — | RESP2 |
| `increx EXAT sets absolute expiry` | both | both | 8.8.0 | 9.2.0 | RESP2 |
| `increx LBOUND and UBOUND both satisfied` | both | both | 8.8.0 | 9.2.0 | RESP2 |
| `increx LBOUND and UBOUND combined range with SATURATE` | both | redis | 8.8.0 | — | RESP2 |
| `increx LBOUND with SATURATE clamps to lower bound` | both | redis | 8.8.0 | — | RESP2 |
| `increx LBOUND without SATURATE rejects underflow with delta 0` | both | redis | 8.8.0 | — | RESP2 |
| `increx PERSIST removes existing expiration` | both | redis | 8.8.0 | — | RESP2 |
| `increx PXAT sets absolute ms expiry` | both | both | 8.8.0 | 9.2.0 | RESP2 |
| `increx UBOUND with SATURATE clamps to upper bound and returns actual delta` | both | redis | 8.8.0 | — | RESP2 |
| `increx UBOUND without SATURATE rejects overflow increment with delta 0` | both | redis | 8.8.0 | — | RESP2 |
| `increx basic with EX and BYINT` | both | both | 8.8.0 | 9.2.0 | RESP2 |
| `increx cluster with EX and SATURATE` | cluster | both | 8.8.0 | 9.2.0 | RESP2 |
| `increx default increment by 1` | both | both | 8.8.0 | 9.2.0 | RESP2 |
| `increx default increments missing key from 0 and existing key by 1` | both | redis | 8.8.0 | — | RESP2 |
| `increx errors on non-numeric value WRONGTYPE and invalid bounds` | both | redis | 8.8.0 | — | RESP2 |
| `increx negative BYINT decrement` | both | both | 8.8.0 | 9.2.0 | RESP2 |
| `increx preserves existing TTL when no expiration option given` | both | redis | 8.8.0 | — | RESP2 |
| `increx with BYFLOAT` | both | both | 8.8.0 | 9.2.0 | RESP2 |
| `increx with LBOUND UBOUND and SATURATE` | both | both | 8.8.0 | 9.2.0 | RESP2 |
| `increx with LBOUND rejection and SATURATE` | both | both | 8.8.0 | 9.2.0 | RESP2 |
| `increx with PERSIST removes ttl` | both | both | 8.8.0 | 9.2.0 | RESP2 |
| `increx with PX and ENX` | both | both | 8.8.0 | 9.2.0 | RESP2 |
| `increx wrongtype error` | both | both | 8.8.0 | 9.2.0 | RESP2 |
| `delifeq command` | both | valkey | — | 9.0.0 | RESP2 |
| `delifeq missing key returns 0` | both | valkey | — | 9.0.0 | RESP2 |
| `delifeq wrongtype error` | both | valkey | — | 9.0.0 | RESP2 |
| `increx with NX and XX (valkey)` | both | valkey | — | 9.2.0 | RESP2 |

### Transaction (22 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `exec command` | standalone | both | 1.2.0 | 1.2.0 | RESP2 |
| `exec without multi returns error` | standalone | both | 1.2.0 | 1.2.0 | RESP2 |
| `multi command` | standalone | both | 1.2.0 | 1.2.0 | RESP2 |
| `multi exec continues on runtime WRONGTYPE error` | standalone | both | 1.2.0 | 1.2.0 | RESP2 |
| `multi exec empty transaction returns empty list` | standalone | both | 1.2.0 | 1.2.0 | RESP2 |
| `multi exec multiple data structures atomically` | standalone | both | 1.2.0 | 1.2.0 | RESP2 |
| `multi exec transaction` | standalone | both | 1.2.0 | 1.2.0 | RESP2 |
| `nested multi returns error` | standalone | both | 1.2.0 | 1.2.0 | RESP2 |
| `discard command` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `discard without multi returns error` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `multi discard clears queued writes completely` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `multi discard transaction` | standalone | both | 2.0.0 | 2.0.0 | RESP2 |
| `unwatch command` | standalone | both | 2.2.0 | 2.2.0 | RESP2 |
| `watch command` | standalone | both | 2.2.0 | 2.2.0 | RESP2 |
| `watch unmodified key allows exec to succeed` | standalone | both | 2.2.0 | 2.2.0 | RESP2 |
| `watch unwatch transaction` | standalone | both | 2.2.0 | 2.2.0 | RESP2 |
| `exec IFNE succeeds on mismatch and aborts on match (valkey 9.2)` | standalone | valkey | — | 9.2.0 | RESP2 |
| `exec NX succeeds on missing key and aborts on existing (valkey 9.2)` | standalone | valkey | — | 9.2.0 | RESP2 |
| `exec XX aborts on missing key and succeeds on existing (valkey 9.2)` | standalone | valkey | — | 9.2.0 | RESP2 |
| `exec conditional multi-key IFEQ all match vs one mismatch (valkey 9.2)` | standalone | valkey | — | 9.2.0 | RESP2 |
| `exec with IFEQ condition succeeds and aborts (valkey)` | standalone | valkey | — | 9.2.0 | RESP2 |
| `exec with IFNE NX XX conditions (valkey)` | standalone | valkey | — | 9.2.0 | RESP2 |

### Vector Set (41 cases)

| Test Case | Mode | Spec | Redis Since | Valkey Since | Protocol |
|---|---|---|---|---|---|
| `vadd BIN binary quantization reports bin in vinfo` | both | redis | 8.0.0 | — | RESP2 |
| `vadd NOQUANT quantization stores exact float vectors` | both | redis | 8.0.0 | — | RESP2 |
| `vadd Q8 quantization reports int8 in vinfo` | both | redis | 8.0.0 | — | RESP2 |
| `vadd basic VALUES and vcard vdim` | both | redis | 8.0.0 | — | RESP2 |
| `vadd dimension mismatch returns error` | both | redis | 8.0.0 | — | RESP2 |
| `vadd update existing element returns 0 and preserves vcard` | both | redis | 8.0.0 | — | RESP2 |
| `vadd with CAS EF and M parameters` | both | redis | 8.0.0 | — | RESP2 |
| `vadd with REDUCE random projection reduces vector-dim` | both | redis | 8.0.0 | — | RESP2 |
| `vadd with SETATTR attaches JSON attributes on creation` | both | redis | 8.0.0 | — | RESP2 |
| `vcard and vdim on missing key` | both | redis | 8.0.0 | — | RESP2 |
| `vector_set RENAME and DEL cluster` | cluster | redis | 8.0.0 | — | RESP2 |
| `vector_set arity errors` | standalone | redis | 8.0.0 | — | RESP2 |
| `vector_set generic RENAME EXISTS and DEL` | standalone | redis | 8.0.0 | — | RESP2 |
| `vector_set ttl preserved across vadd vsetattr and vrem` | both | redis | 8.0.0 | — | RESP2 |
| `vector_set updating element preserves attributes unless overwritten` | both | redis | 8.0.0 | — | RESP2 |
| `vector_set vsim invalid FILTER expression returns syntax error` | both | redis | 8.0.0 | — | RESP2 |
| `vector_set wrongtype errors` | both | redis | 8.0.0 | — | RESP2 |
| `vemb RAW returns quantization format and payload` | both | redis | 8.0.0 | — | RESP2 |
| `vemb returns vector values and nil for missing element or key` | both | redis | 8.0.0 | — | RESP2 |
| `vgetattr on missing element or key returns nil` | both | redis | 8.0.0 | — | RESP2 |
| `vinfo returns metadata and nil on missing key` | both | redis | 8.0.0 | — | RESP2 |
| `vlinks returns neighbor layers and WITHSCORES` | both | redis | 8.0.0 | — | RESP2 |
| `vrandmember single positive negative and zero counts` | both | redis | 8.0.0 | — | RESP2 |
| `vrem deletes element and auto-deletes key when empty` | both | redis | 8.0.0 | — | RESP2 |
| `vrem on missing key returns 0` | both | redis | 8.0.0 | — | RESP2 |
| `vsetattr and vgetattr set update and clear JSON attributes` | both | redis | 8.0.0 | — | RESP2 |
| `vsetattr on missing element or key returns 0` | both | redis | 8.0.0 | — | RESP2 |
| `vsim ELE finds similar items to existing element` | both | redis | 8.0.0 | — | RESP2 |
| `vsim ELE on missing element returns error` | both | redis | 8.0.0 | — | RESP2 |
| `vsim FILTER expression filters by JSON attributes` | both | redis | 8.0.0 | — | RESP2 |
| `vsim FILTER with OR and numeric inequality` | both | redis | 8.0.0 | — | RESP2 |
| `vsim VALUES ranks closest vectors with COUNT and TRUTH` | both | redis | 8.0.0 | — | RESP2 |
| `vsim WITHATTRIBS returns element JSON attributes` | both | redis | 8.0.0 | — | RESP2 |
| `vsim WITHSCORES and WITHATTRIBS combined` | both | redis | 8.0.0 | — | RESP2 |
| `vsim WITHSCORES returns descending similarity scores` | both | redis | 8.0.0 | — | RESP2 |
| `vsim on missing key returns empty list` | both | redis | 8.0.0 | — | RESP2 |
| `vsim with EF FILTER-EF and NOTHREAD options` | both | redis | 8.0.0 | — | RESP2 |
| `vsim EPSILON limits maximum distance` | both | redis | 8.2.0 | — | RESP2 |
| `vector_set UTF-8 element names and JSON attributes` | both | redis | 8.4.0 | — | RESP2 |
| `vismember checks element existence` | both | redis | 8.4.0 | — | RESP2 |
| `vrange returns lexicographical ranges inclusive exclusive and COUNT` | both | redis | 8.4.0 | — | RESP2 |

