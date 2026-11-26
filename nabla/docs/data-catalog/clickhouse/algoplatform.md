# ClickHouse database `algoplatform`

Status: all schemas on this page are **reported** from internal documentation;
none has been observed from ClickHouse. Inventory is schema-only because the
execution data includes personal and confidential identifiers.

## Evidence and restricted-data boundary

The user supplied the documentation on 2026-09-07; the source page was last
edited 2026-03-16. No database query was run. Author identity and all supplied
example values were intentionally omitted. Cluster placement, physical DDL,
access, ownership, population and freshness are unresolved.

The source describes AC Guardian as an internal pre-trade technical/compliance
control and storage system for exchange/OTC orders and executions, including
MiFID II algorithmic-trading requirements. This indicates compliance-sensitive
data; it does not authorize access or downstream use.

### Data classification boundary

`t_trade` contains or can contain:

- trader login (`on_behalf_of_sub_id`): personal identifier;
- client code (`client_id`): confidential client identifier;
- legal-entity code (`legal_entity`);
- internal algorithm, order, parent order, original order and session IDs.

Do not store values from these fields in this repository. Do not run row
samples, exports, joins or cardinality queries over identifiers without an
approved purpose, owner authorization, data-minimization/redaction design and
output review. Metadata-only DDL inspection is the default safe boundary.

## Object index and naming conflicts

| Reported object | Heading variant | Purpose |
|---|---|---|
| `algoplatform.t_trade` | `t_trade` | executions |
| `algoplatform.t_order_second` | `t_orders_second` | per-second order frequency |
| `algoplatform.t_order_minute` | `t_orders_minute` | per-minute order frequency |

Physical names must be confirmed with bounded system metadata.

## `algoplatform.t_trade`

| Column | Reported type | Required | Reported meaning |
|---|---|---:|---|
| `ulid` | `FixedString(26)` | yes | Entity identifier |
| `time` | `DateTime64(6, 'Europe/Moscow')` | yes | Transaction time |
| `record_id` | `UInt64` | yes | Unique record identifier, described as execution time in microseconds |
| `id` | `String` | yes | Order identifier plus session identifier |
| `ex_destination` | `String` | yes | Trading mode/destination |
| `algo_source_system` | `String` | yes | Additional algorithm/source/instance identifier |
| `algo_id` | `String` | yes | Algorithm identifier |
| `type` | `String` | no | Additional order type |
| `on_behalf_of_sub_id` | `String` | no | Trader login; personal identifier |
| `legal_entity` | `String` | yes | Legal-entity code |
| `local_receive_time` | `DateTime64` | yes | Message receive date/time, described as MSK |
| `clordid` | `String` | yes | Order identifier |
| `orig_clordid` | `String` | no | Original order for cancel/replace |
| `parent_clordid` | `String` | no | Parent order for child/WAP orders |
| `exec_type` | `FIXEDString(1)` | yes | Execution type |
| `ord_status` | `FIXEDString(1)` | yes | Order status |
| `symbol` | `String` | yes | Instrument code |
| `side` | `FIXEDString(1)` | yes | Direction |
| `order_type` | `FIXEDString(1)` | yes | Market/limit order type |
| `order_qty` | `Int64` | no | Order quantity |
| `leaves_qty` | `Int64` | no | Unfilled quantity |
| `cum_qty` | `Int64` | no | Cumulative filled quantity |
| `last_qty` | `Int64` | yes | Quantity in this execution |
| `lot_size` | `Int32` | no | Lot size |
| `last_px` | `Decimal64(10)` | yes | Execution price |
| `price` | `Decimal64(10)` | no | Order price |
| `settl_currency` | `String` | no | Settlement currency |
| `settl_curr_fx_rate` | `Decimal64(10)` | no | Nominal-to-settlement currency rate |
| `price_settl_currency` | `Decimal64(10)` | no | Price in settlement currency |
| `order_restrictions` | `FixedString(1)` | no | Market-maker flag/restriction |
| `trade_date` | `DATE` | yes | Trade date |
| `client_id` | `String` | no | Client code, populated for client orders |
| `trade_volume` | `Decimal64(10)` | no | Trade volume from checking core |
| `calc_type` | `String` | no | Volume-calculation formula/category |
| `instr_type` | `String` | no | Instrument type |
| `write_time` | `DateTime64(6, 'Europe/Moscow')` | yes | Table write time |

Source type spellings `FIXEDString` and `DATE` are preserved; likely
ClickHouse spellings must be obtained from `DESCRIBE TABLE`.

The source does not provide authoritative dictionaries for `exec_type`,
`ord_status`, `side`, `order_type` or `order_restrictions`; example codes are
not sufficient to define FIX semantics. `id`, `clordid`, `orig_clordid`,
`parent_clordid` and `record_id` uniqueness/version relationships are
unresolved.

The claim that `record_id` uses execution time in microseconds needs checking:
timestamp-derived identifiers can collide across parallel executions and the
source example's magnitude does not by itself establish microsecond encoding.

## `t_order_second` and `t_order_minute`

Both tables have the same reported schema and differ by stated aggregation
frequency:

| Column | Reported type | Marker | Reported meaning/status |
|---|---|---:|---|
| `ulid` | `FixedString(26)` | yes | Entity identifier |
| `time` | `DateTime` | `-` | Message send time; source marker formatting is ambiguous |
| `record_id` | `UInt64` | `+` | Unique record ID, described as microsecond execution time |
| `algo_id` | `String` | `+` | Algorithm identifier; source description incorrectly says order+session |
| `instrument_type` | `String` | `+` | Instrument type; source description incorrectly says trading mode |
| `new` | `Int32` | `+` | Presumed new-order counter; source description is unrelated |
| `cancel` | `Int32` | `+` | Presumed cancel counter; source description is unrelated |
| `replace` | `Int32` | `+` | Presumed replace counter; source description is unrelated |
| `ioc` | `Int32` | `+` | Presumed IOC counter; source description is unrelated |
| `limit` | `Int32` | `+` | Presumed limit-order counter; source description is unrelated |
| `timestamp` | `DateTime64` | `+` | Message date/time, described as MSK |
| `kafka_time` | `DateTime64(6, 'Europe/Moscow')` | `+` | Kafka write time |
| `write_time` | `DateTime64(6, 'Europe/Moscow')` | `+` | Table write time |

Counter meanings derived from names are explicitly **inferred**. The source
descriptions for `new`, `cancel`, `replace`, `ioc` and `limit` repeat unrelated
algorithm/login/legal-entity descriptions and cannot be trusted as contracts.

`limit` is an SQL keyword; quote it as an identifier only after physical name
verification. The tables' stated second/minute grain does not establish:

- which timestamp defines the bucket;
- interval closure and timezone;
- whether rows are per algorithm only or also instrument type/source instance;
- whether `ioc` and `limit` overlap `new`, `cancel` or `replace`;
- whether late/corrected events revise earlier buckets;
- whether counts represent submitted, accepted, rejected or externally sent
  requests.

## Point-in-time boundary

For executions, distinguish exchange/business transaction `time`, local receive
time and database write time. For frequency aggregates, distinguish send
`time`, message `timestamp`, Kafka time and write time. Do not treat any earlier
timestamp as data availability until ingestion and revision rules are observed.

## Verification priorities

1. Obtain data-owner/security approval before any row-level query; keep initial
   checks metadata-only and free of identifier values.
2. Resolve physical table names, type spellings, nullability, engine, keys,
   partitions, TTL and access controls via bounded metadata.
3. Obtain authoritative FIX/code dictionaries and identifier lineage for
   execution/current-order reconstruction.
4. Define the exact second/minute aggregation formula, dimensions, bucket
   timestamp, overlap between counters and late-event policy.
5. Validate `record_id` construction/uniqueness without emitting raw IDs.
6. Establish timestamp precision/timezones and bounded aggregate-only coverage,
   missingness and latency checks approved for compliance-sensitive data.
7. Record approved consumers, retention, purpose limitation and required
   pseudonymization before connecting to downstream research or simulation.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
