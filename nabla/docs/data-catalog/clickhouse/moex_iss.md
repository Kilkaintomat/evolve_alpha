# ClickHouse database `moex_iss`

Status: all schemas on this page are **reported** from internal documentation;
none has been observed from ClickHouse. Use is additionally blocked by an
unresolved contractual-entitlement gate.

## Evidence and use boundary

The user supplied the documentation on 2026-09-07; the source page was last
edited 2026-02-27. No database or ISS query was run. Author identity is
intentionally omitted. Cluster placement, physical DDL, population, access and
freshness remain unresolved.

The source describes MOEX ISS as an HTTP interface providing market/reference
metadata, candles, anonymous trades, quotes and history, either real time by
subscription or delayed without subscription. This describes ISS generally;
it does not establish the update mode of these ClickHouse tables.

### Contractual-use restriction

The supplied source states that ISS information is for familiarization only
and that any other use requires an agreement with MOEX, including profit-making
use, services, derived materials/data, products or provision to third parties.

Consequently, this catalog does **not** approve these tables for research,
simulation, production, redistribution or derived datasets. Before any such
use, establish the organization's applicable MOEX agreement, entitlement and
permitted consumers with the responsible data owner/legal function.

This is a reported documentation restriction, not legal advice or an
independent interpretation of the current MOEX terms.

## Source notation

`[+]` and `[-]` reproduce source markers. Their formal meaning is not defined
in the supplied page, so neither is treated as proven ClickHouse nullability.
Unparameterized `DateTime64` requires verification of precision and timezone.

## Object index

| Object | Reported purpose | Use status |
|---|---|---|
| `t_trades_yield` / `t_trades_yields` | trade-level yield analytics by instrument and board | name conflict; entitlement unresolved |
| `t_option_series` | option-series aggregates | entitlement unresolved |
| `t_option_board` | option board, Greeks, theoretical and market values | entitlement unresolved |

## `t_trades_yield` / `t_trades_yields`

The purpose heading uses singular `moex_iss.t_trades_yield`; the schema heading
uses plural `moex_iss.t_trades_yields`. Do not select either name until system
catalog verification.

Reported purpose: obtain all trades for a selected instrument and trading
board, with calculated yield parameters.

| Column | Reported type | Marker | Reported meaning |
|---|---|---:|---|
| `ulid` | `FixedString(26)` | `+` | Entity identifier |
| `time` | `DateTime64` | `+` | Tick timestamp; date-time marker used in KBD calculations |
| `trade_id` | `Int64` | `-` | Trade number |
| `symbol` | `String` | `-` | Instrument |
| `board_id` | `String` | `-` | Trading-board identifier |
| `yield_date_type` | `String` | `-` | Date basis for the yield parameter: offer, maturity or MBS |
| `effective_yield` | `Decimal64(6)` | `-` | Effective yield |
| `duration` | `Int32` | `-` | Duration in days |
| `z_spread_bp` | `Int32` | `-` | Z-spread |
| `g_spread_bp` | `Int32` | `-` | G-spread |
| `sys_time` | `DateTime64` | `-` | System data-load time; service field |
| `seq_num` | `UInt32` | `+` | Instrument update sequence |
| `write_time` | `DateTime64` | `+` | ClickHouse write time |

Unresolved contract details:

- whether `trade_id` is unique within symbol/board/date or another scope;
- basis-point scaling/sign conventions and day-count/maturity assumptions;
- exact meaning of KBD and the calculation version represented by `time`;
- use of `sys_time` versus `write_time` for point-in-time availability;
- supported `yield_date_type` domain beyond the three examples.

## `t_option_series`

| Column | Reported type | Marker | Reported meaning |
|---|---|---:|---|
| `ulid` | `FixedString(26)` | `+` | Entity identifier |
| `time` | `DateTime64` | `+` | Tick timestamp |
| `option_series_code` | `String` | `+` | Option-series code |
| `asset_code` | `String` | `+` | Underlying-asset code |
| `asset_type` | `String` | `+` | Underlying-asset type |
| `futures_code` | `String` | `-` | Futures instrument code |
| `series_type` | `String` | `-` | Expiry class: `W` weekly, `M` monthly, `Q` quarterly |
| `expiration_date` | `DateTime64` | `-` | End of exercise period |
| `central_strike` | `Decimal(18, 6)` | `-` | Central strike |
| `put_volume_rub` | `Decimal(38, 10)` | `-` | Put turnover in rubles |
| `put_volume_contracts` | `Decimal(38, 10)` | `-` | Put turnover in contracts |
| `put_open_position` | `Decimal(38, 10)` | `-` | Put open interest in contracts |
| `put_oi_change` | `Decimal(38, 10)` | `-` | Put open-interest change versus prior close |
| `call_volume_rub` | `Decimal(38, 10)` | `-` | Call turnover in rubles |
| `call_volume_contracts` | `Decimal(38, 10)` | `-` | Call turnover in contracts |
| `call_open_position` | `Decimal(38, 10)` | `-` | Call open interest in contracts |
| `call_oi_change` | `Decimal(38, 10)` | `-` | Call open-interest change versus prior close |
| `update_time` | `DateTime64` | `+` | Source update time |
| `capture_time` | `DateTime64` | `+` | Collector capture time |
| `reader_write_db_time` | `DateTime64` | `+` | Time data was sent for persistence |
| `write_time` | `DateTime64` | `+` | ClickHouse write time |

Grain is likely series/update but remains **inferred**, not established. The
aggregation window for volume/open-interest fields, reset cadence, correction
rules, option-series lifecycle and whether `expiration_date` carries meaningful
time-of-day are unresolved.

## `t_option_board`

| Column | Reported type | Marker | Reported meaning |
|---|---|---:|---|
| `ulid` | `FixedString(26)` | `+` | Entity identifier |
| `time` | `DateTime64` | `+` | Tick timestamp |
| `option_series_code` | `String` | `+` | Option name/series code |
| `option_type` | `String` | `+` | `call` or `put` |
| `sec_id` | `String` | `+` | Unique short instrument code |
| `delta` | `Decimal(38, 10)` | `-` | Sensitivity to underlying-price change |
| `gamma` | `Decimal(38, 10)` | `-` | Rate of delta change versus underlying price |
| `theta` | `Decimal(38, 10)` | `-` | Time-decay measure |
| `rho` | `Decimal(38, 10)` | `-` | Expected price change for a 1% risk-free-rate change |
| `theor_price` | `Decimal(18, 10)` | `-` | Theoretical option price |
| `theor_price_rub` | `Decimal(18, 10)` | `-` | Theoretical option price in rubles |
| `last` | `Decimal(18, 6)` | `-` | Last trade price |
| `offer` | `Decimal(18, 6)` | `-` | Best offer |
| `bid` | `Decimal(18, 6)` | `-` | Best bid |
| `num_trades` | `UInt32` | `-` | Number of trades |
| `strike` | `Decimal(18, 6)` | `-` | Strike price |
| `volatility` | `Decimal(38, 10)` | `-` | Volatility |
| `intrinsic_value` | `Decimal(38, 10)` | `-` | Intrinsic value |
| `timed_value` | `Decimal(38, 10)` | `-` | Time-related portion of the option premium |
| `capture_time` | `DateTime64` | `+` | Collector capture time |
| `reader_write_db_time` | `DateTime64` | `+` | Time data was sent for persistence |
| `write_time` | `DateTime64` | `+` | ClickHouse write time |

The source column is `timed_value`; it must not be silently renamed to the more
usual “time value”. Units, Greek conventions, volatility scale, risk-free-rate
assumptions, pricing model, snapshot grain and missing-market-value behavior are
all unresolved.

## Verification priorities

1. Establish contractual entitlement and approved projects before querying
   payloads or using these data beyond schema inventory.
2. Resolve the singular/plural trade-yield object name through bounded
   `system.tables`/`system.columns` metadata.
3. Confirm physical types, source-marker meaning, precision/timezone, engine,
   keys and TTL with bounded metadata queries.
4. Define event/update/capture/write timestamps and point-in-time policy.
5. Qualify yield methodology and option model/Greek conventions with the data
   owner; schema alone is insufficient for research interpretation.
6. Only after entitlement, observe bounded coverage/cardinality and one safe
   non-sensitive aggregate per selected table.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
