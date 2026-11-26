# ClickHouse database `moex_otc`

Status: all schemas on this page are **reported** from internal documentation;
none has been observed from ClickHouse.

## Evidence boundary

The user supplied the documentation on 2026-09-07; the source page was last
edited 2025-08-12. No database query was run. Author identity is intentionally
omitted. Cluster placement, physical DDL, access, population and freshness are
unresolved.

The source describes OTC Monitor as MOEX's off-exchange trade-reporting system.
This establishes reported system purpose, not legal status, completeness or
permission to use the data for a particular project.

`[+]` reproduces the source marker. The `t_security_definition` source labels
that column “NOT Null”, so `+` is reported there as a not-null claim; physical
nullability must still be checked. `DateTime64` precision/timezone and the
physical `Enum` mapping are not specified.

## Object index

| Object | Reported purpose | Critical unresolved contract |
|---|---|---|
| `t_trade` | register of reported OTC trades | revisions and deletions |
| `t_security_definition` | securities/reference data for OTC Monitor | attribute-code mapping and version grain |

## `t_trade`

| Column | Reported type | Marker | Reported meaning |
|---|---|---:|---|
| `ulid` | `FixedString(26)` | `+` | Entity identifier |
| `time` | `DateTime64` | `+` | Tick timestamp; transaction-recording time in MOEX |
| `symbol` | `String` | `+` | Security code |
| `entry_type` | `String` | `+` | Market-data type; `2` = Trade |
| `trade_id` | `UInt64` | `+` | Registration identifier retained when a trade report is changed or deleted |
| `price` | `Decimal64(6)` | `+` | Price of one security |
| `size` | `Int64` | `+` | Number of securities |
| `trade_volume` | `Decimal64(2)` | `+` | Trade volume in rubles |
| `currency` | `String` | `+` | Currency code, documented as always `RUB` |
| `settl_currency` | `String` | `+` | Currency of the cash obligation |
| `cfi_code` | `String` | `+` | ISO financial-instrument classification code |
| `aggressor_side` | `Enum` | `+` | Reported aggressive side: `SELL` or `BUY` |
| `seq_num` | `UInt64` | `+` | Message sequence number |
| `rpt_seq` | `UInt32` | `+` | Last incremental update included in current instrument snapshot |
| `sending_time` | `DateTime64` | `+` | Exchange packet send time |
| `capture_time` | `DateTime64` | `+` | Collector packet capture time |
| `collector_decode_time` | `DateTime64` | `+` | Packet sent to decoder |
| `collector_queue_time` | `DateTime64` | `+` | Packet placed in queue |
| `collector_sending_time` | `DateTime64` | `+` | Collector sends data for persistence |
| `reader_capture_time` | `DateTime64` | `+` | Loader captures data |
| `reader_write_db_time` | `DateTime64` | `+` | Loader sends data to database |

### Critical revision boundary

The source explicitly says that a changed or deleted trade report retains its
original registration `trade_id`. However, no action, deletion, status or
version column is present in the supplied schema.

Therefore:

- `trade_id` must not be treated as one immutable economic trade row;
- deduplicating arbitrarily by `trade_id` may resurrect a deleted report or
  select a stale version;
- a latest-version rule based on sequence/lifecycle timestamps is not approved
  until the encoding of change/deletion is observed;
- current-state and point-in-time reconstructions are both unresolved.

`aggressor_side` is described using active/passive exchange-order language.
Whether that field has the same meaning for OTC-reported trades, is populated
by the reporting party, or uses a sentinel/default must be confirmed.

`trade_volume` and `currency='RUB'` describe a ruble measure, while
`settl_currency` may describe a different obligation currency. Consumers must
not use `currency` as a substitute for settlement currency.

## `t_security_definition`

| Column | Reported type | Marker | Reported meaning |
|---|---|---:|---|
| `ulid` | `FixedString(26)` | `+` | Entity identifier |
| `time` | `DateTime64` | `+` | Tick timestamp; transaction-recording time in MOEX |
| `symbol` | `String` | `+` | Security code |
| `security_desc` | `String` | none | Security issuer name |
| `security_id` | `UInt64` | `+` | Numeric instrument code, unique within market segment |
| `security_id_source` | `UInt32` | `+` | Identifier type; `8` = Exchange Symbol |
| `security_alt_id` | `String` | `+` | Symbolic security code |
| `security_alt_id_source` | `String` | `+` | Alternate-ID class; `4` = ISIN |
| `cfi_code` | `String` | `+` | ISO financial-instrument classification code |
| `market_id` | `String` | `+` | MIC; documented `MOEX` |
| `market_segment_id` | `String` | `+` | Segment; `Q` = OTC trades |
| `md_feed_type` | `String` | none | Feed type |
| `market_depth` | `UInt32` | none | Aggregated-book depth |
| `md_book_type` | `UInt32` | none | `1` Top of Book, `2` Price Depth |
| `instr_attrib_type` | `Int32` | `+` | Security-attribute type |
| `instr_attrib_value` | `String` | `+` | Attribute value |
| `underlying_qty` | `Decimal64(6)` | none | Instrument nominal value |
| `underlying_currency` | `String` | none | Nominal-value currency |
| `in_list` | `FixedString(1)` | `+` | Admission-to-organized-trading flag |
| `seq_num` | `UInt64` | `+` | Message sequence number |
| `sending_time` | `DateTime64` | `+` | Exchange packet send time |
| `capture_time` | `DateTime64` | `+` | Collector packet capture time |
| `collector_decode_time` | `DateTime64` | `+` | Packet sent to decoder |
| `collector_queue_time` | `DateTime64` | `+` | Packet placed in queue |
| `collector_sending_time` | `DateTime64` | `+` | Collector sends data for persistence |
| `reader_capture_time` | `DateTime64` | `+` | Loader captures data |
| `reader_write_db_time` | `DateTime64` | `+` | Loader sends data to database |

Reported `instr_attrib_type` meanings:

| Code | Attribute value meaning |
|---:|---|
| `200` | total securities issued, units |
| `204` | state registration number |
| `205` | full issuer or responsible entity/management-company name |
| `206` | mutual-fund name |
| `207` | security kind/category/type |
| `208` | security kind |

The source layout interleaves codes and descriptions, so this mapping is a
faithful reading but remains **reported** and should be reconciled against the
feed specification or bounded values.

`in_list='Y'` means admitted to organized MOEX trading. `N` means either not
admitted or a foreign issuer security listed without an issuer agreement; it
must not be interpreted as a single reason category.

## Verification priorities

1. Determine how add/change/delete events are represented for a persistent
   `trade_id`; do this before any current-state or historical trade analysis.
2. Confirm `Enum` values and aggressor-side semantics for OTC reports.
3. Run bounded `DESCRIBE TABLE`/`SHOW CREATE TABLE` to establish physical types,
   nullability/defaults, engine, keys, partitioning and TTL.
4. Establish `seq_num`/`rpt_seq` reset and ordering scope plus lifecycle
   timestamp precision/timezone.
5. Verify monetary units and relationship between RUB `trade_volume`, trade
   `price`, `size` and `settl_currency`.
6. Confirm reference-data version grain and the `instr_attrib_type` mapping.
7. Observe bounded date/symbol/CFI coverage, duplicates and update cadence.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
