# ClickHouse database `spfi`

Status: all schemas on this page are **reported** from internal documentation;
none has been observed from ClickHouse.

## Evidence and payload boundary

The user supplied the documentation on 2026-09-07; the source page was last
edited 2025-09-19. No database query was run. Author identity is intentionally
omitted. Cluster placement, physical DDL, access, population and freshness are
unresolved.

The source describes the MOEX standardized-derivatives market (СПФИ), including
IRS/OIS/basis swaps, FX swaps, cross-currency swaps, forwards and NDFs. This is
a reported product universe, not observed symbol coverage.

`security_xml` is a raw FpML contract description. It may contain detailed
contract terms and is proprietary payload: store schemas and parser contracts
only; do not copy XML rows into this repository or perform broad XML exports
during inventory.

`[+]`/`[-]` reproduce source markers; absence is not treated as physical
nullability. `DateTime64` precision/timezone remains unspecified except where a
description states MSK.

## Object index

| Object | Reported purpose |
|---|---|
| `t_order_book_flat` | 20-level standardized-derivatives book |
| `t_template_instrument` | raw FpML instrument template/static data |
| `t_trade` | trades / market data with raw FpML |
| `vw_template_instrument` / `vm_template_instrument` | parsed instrument/swap template |
| `vw_trade` | parsed trade, cash-flow, schedule and rate data |

## `t_order_book_flat`

```text
ulid FixedString(26) [+]; time DateTime64 [+]
symbol LowCardinality(String) [+]; exchange_symbol LowCardinality(String) [+]
bid_price_{1..20} Decimal(18,6); bid_size_{1..20} Decimal(18,6)
ask_price_{1..20} Decimal(18,6); ask_size_{1..20} Decimal(18,6)
kafka_time DateTime64 [+]; write_time DateTime64 [+]
```

`time` is collector processing time in MSK, not explicitly an exchange event
timestamp. `symbol` is described as an index identifier with trading mode;
`exchange_symbol` as the index code. Exact symbology and whether the product
universe is broader than indices are unresolved.

The source contains extra closing parentheses in both size types and describes
the ask range once as `[2.210]`; the normalized signature above is an
**inference** from the stated 20-level purpose. Physical columns/types must be
checked before querying. Empty-level encoding, snapshot cadence, deduplication,
units and retention are unresolved.

## `t_template_instrument`

| Column | Reported type | Marker | Reported meaning |
|---|---|---:|---|
| `ulid` | `FixedString(26)` | `+` | Entity identifier |
| `time` | `DateTime64` | `+` | Tick timestamp |
| `symbol` | `String` | `+` | Financial-instrument identifier |
| `security_xml` | `String` | `+` | FpML contract description |
| `kafka_offset` | `Int64` | `+` | Per-Kafka-partition message identifier/offset |
| `capture_time` | `DateTime64` | `+` | Collector capture time |
| `reader_write_db_time` | `DateTime64` | `+` | Time sent for persistence |
| `write_time` | `DateTime64` | `+` | ClickHouse write time |

`kafka_offset` is unique only within a Kafka partition by standard semantics;
the source calls it unique per message in a partition. Partition/topic identity
is absent, so `kafka_offset` alone is not an approved global key.

## `t_trade`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
trade_id String [+]; trade_date Date32 [+]; price Decimal64(6) [+]
size Int64 [+]; price_type Int32 [+]; сurrency String [+]
settl_currency String [+]; maturity_date Date32 [+]; match_status String
trade_report_type Int32; exec_type String; settl_date Date32; side Int32 [+]
seq_num Int64 [+]; security_xml String [+]; kafka_offset Int64 [+]
sending_time DateTime64 [+]; capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]; write_time DateTime64 [+]
```

The reported `сurrency` starts with Cyrillic `с` (U+0441), not Latin `c`.
Treat the physical identifier as unresolved; clients should not silently
normalize it.

Domains:

- `price_type`: `1` percentage, `2` per share, `3` fixed amount, `22` basis
  points, `24` rate;
- `match_status`: `0` compared, `1` uncompared;
- `trade_report_type`: `0` submit, `3` decline;
- `exec_type`: `F` trade, `H` trade cancel;
- `side`: `1` buy, `2` sell; whether this is reporting-party, payer/receiver or
  economic direction for each product needs qualification.

`time` is trade date/time; `trade_date` is registration date, `settl_date`
deal-start date, and `maturity_date` final settlement date. Revision identity,
cancellation/decline application order, `trade_id` reuse and point-in-time
availability must be defined before current-state use.

## `vw_template_instrument` / `vm_template_instrument`

The section heading and example use `spfi.vw_template_instrument`; the internal
schema label says `spfi.vm_template_instrument`. The physical name is
unresolved.

Reported identity/lifecycle fields:

```text
ulid FixedString(26) [+]; symbol String [+]; time DateTime64 [+]
trade_date Date32; capture_time DateTime64 [+]
```

Reported parsed near/far FX-swap groups each include:

```text
{near,far}_amount_{1,2} Decimal64(2)
{near,far}_bisiness_center_{1,2} String
{near,far}_currency_{1,2} String
{near,far}_date_adjusted_{1,2} Date32
{near,far}_date_unadjusted_{1,2} Date32
{near,far}_day_convention_{1,2} String
{near,far}_dealt_currency String
{near,far}_exchange_rate Decimal64(6)
{near,far}_quote_basis String
{near,far}_quote_currency_{1,2} String
{near,far}_value_date Date32
```

Additional `cleared_date Date32` is the CCP clearing/novation date. The source
spelling `bisiness` is preserved. The `far_currency_2` prose incorrectly says
“first currency”; exact parser mapping should be tested against FpML structure.

Supported reported business-day conventions are `FOLLOWING`, `FRN`,
`MODFOLLOWING`, `PRECEDING`, `MODPRECEDING`, `NEAREST`, `NONE` and
`NotApplicable`.

The example passes `symbol`, `start_time` and `end_time`, but parameter types
and exact object kind are not separately documented.

## `vw_trade`

The view carries the following reported base trade fields, then parses cash
flows, schedules, notionals and rates from FpML. Identifier spelling `сurrency`
remains as reported.

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
trade_id String [+]; trade_date Date32 [+]; price Decimal64(6) [+]
size Int64 [+]; price_type Int32 [+]; сurrency String [+]
settl_currency String [+]; maturity_date Date32 [+]; match_status String
trade_report_type Int32; exec_type String; settl_date Date32; side Int32 [+]
seq_num Int64 [+]
```

### Cash-period fields

```text
cash_period_adjusted Date32
cash_period_forecast_currency String
cash_period_forecast_amount Decimal64(6)
cash_period_present_amount String
cash_period_present_currency Decimal64(6)
cash_period_calculation_adjusted_start_date Date32
cash_period_calculation_adjusted_end_date Date32
cash_period_calculation_notional_amount Decimal64(6)
cash_period_calculation_fixed_rate Decimal64(6)
cash_period_calculation_forecast_currency String
cash_period_calculation_forecast_amount Decimal64(6)
cash_period_forecast_day_count_year_fraction Decimal64(6)
cash_period_discount_factor Decimal64(6)
```

The types/descriptions for `cash_period_present_amount` and
`cash_period_present_currency` appear swapped: the former is `String` but
described as currency; the latter is decimal but described as amount. Preserve
physical names until verified.

### Effective/termination and calculation schedule

```text
effective_date_adjusted Date32 [-]; effective_date_unadjusted Date32 [-]
effective_convention String [-]; effective_center String [-]
termination_date_adjusted Date32 [-]; termination_date_unadjusted Date32 [-]
termination_convention String [-]; termination_center String [-]
calculation_period_adjustments_convention String [-]
calculation_period_adjustments_center String [-]; stub_period_type String [-]
calculation_frequency_period_multiplier Int32 [-]
calculation_frequency_period String [-]
calculation_frequency_roll_convention String [-]
calculation_period_reference String [-]
```

`stub_period_type`: `ShortInitial`, `ShortFinal`, `LongInitial`, `LongFinal`.
Frequency periods: `T` term, `D` day, `W` week, `M` month, `Y` year; `T`
requires multiplier 1. Roll conventions include `EOM`, `FRN`, `IMM`,
`IMMCAD`, `IMMAUD`, `IMMNZD`, `SFE`, `NONE`, numeric month days `1..30`, and
weekday codes `MON..SUN`.

### Payment schedule

```text
payment_frequency_period_multiplier Int32 [-]
payment_frequency_period String [-]; pay_relative_to String [-]
payment_offset_multiplier Int32 [-]; payment_offset_period String [-]
payment_offset_day_type String [-]
payment_adjustments_convention String [-]; payment_adjustments_center String [-]
```

`pay_relative_to`: calculation-period start/end, last pricing date, reset date
or valuation date. Day types include Business, Calendar, CommodityBusiness,
CurrencyBusiness, ExchangeBusiness and ScheduledTradingDay.

### Floating-rate reset schedule

```text
reset_period_reference String [-]
reset_frequency_period_multiplier Int32; reset_frequency_period String
reset_relative_to Date32; reset_fixing_period_multiplier Int32
reset_fixing_period String; reset_fixing_day_type String
reset_fixing_convention String; reset_fixing_center String
reset_fixing_day_relative_to String; reset_adjustment_convention String
reset_adjustment_center String
```

`reset_relative_to` is reported as `Date32`, while documented values are
`CalculationPeriodStartDate` and `CalculationPeriodEndDate`. This is a direct
type/domain conflict requiring physical verification.

### Notional, fixed/floating rate and exchanges

```text
notional_step_initial_value Decimal64(6) [-]
notional_step_step_value Decimal64(6) [-]; notional_step_step_date Date32 [-]
notional_step_currency String [-]; fixed_rate_initial_value Decimal64(6) [-]
fixed_rate_step_date Date32 [-]; fixed_rate_step_value Decimal64(6) [-]
day_count_fraction String [-]; floating_rate_index String [-]
floating_rate_calculation_period_multiplier Int32 [-]
floating_rate_calculation_period String [-]
initial_exchange bool [-]; final_exchange bool [-]; intermediate_exchange bool [-]
sending_time DateTime64 [+]; capture_time DateTime64 [+]
```

Fixed rate is documented as a decimal fraction (`5%` stored as `0.05`). The
three exchange flags indicate initial/final/intermediate notional exchanges.
Lowercase `bool` is retained as source notation.

Business-day convention domains match the template view. XML parser version,
which FpML legs/streams create multiple rows, missing-node defaults, scale,
currency identity and view grain are unresolved.

## Verification priorities

1. Resolve `vw_` versus `vm_`, Cyrillic `сurrency`, malformed Decimal types,
   swapped cash-period fields and `reset_relative_to` via bounded
   `DESCRIBE TABLE`/`SHOW CREATE TABLE`.
2. Establish trade current-state rules for submit/decline and trade/cancel by
   `trade_id`, sequence and lifecycle timestamps.
3. Identify the XML parser/version and validate field lineage against one
   authorized, redacted/non-sensitive contract fixture—not a broad row export.
4. Define view grain for multi-leg swaps, cash periods, steps and resets.
5. Establish timezone/precision and point-in-time ordering across trade,
   registration, exchange-send, capture, Kafka and write timestamps.
6. Qualify quote basis, currency order, calendars, day-count, discount factors,
   rate scale, notional schedules and payment/reset conventions.
7. Observe bounded product/symbol/date coverage, keys, engine, partitioning,
   TTL and update cadence.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
