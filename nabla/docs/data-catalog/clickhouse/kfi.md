# ClickHouse database `kfi`

Status: all eight schemas are **reported** from internal documentation; none
has been observed from ClickHouse.

## Evidence and use boundary

The user supplied the documentation on 2026-09-08; the source page was last
edited 2026-02-27. No database query was run. Document-author identities,
instrument examples, disclosure text, notes, user/application values and table
rows were intentionally omitted. Physical DDL, cluster placement, access,
ownership, engines, keys, coverage, freshness, retention and approved consumers
remain unresolved.

Corporate-event text, operational user identifiers and source-system metadata
may be sensitive even when some underlying facts are public. This catalog is
schema-only and does not authorize row sampling, export, identity analysis or
trading use.

## Object index

| Table | Reported purpose |
|---|---|
| `t_cbrate` | Bank of Russia key rate |
| `t_fxcb` | official Bank of Russia FX rates |
| `t_ruonia` | RUONIA rates |
| `t_corporation_action` | corporate actions by instrument |
| `t_corporation_event` | detailed corporate events by instrument |
| `t_instrument_data` | typed instrument-parameter values |
| `t_instrument_data_type` | instrument-parameter type definitions |
| `t_index` | index values |

## Rates and indices

### `t_cbrate`

```text
ulid FixedString(26) [+]
time DateTime64 [+]
symbol LowCardinality(String) [+]
rate Decimal64(2) [+]
publication_date DateTime64 [+]
use_date DateTime64 [+]
capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
write_time DateTime64 [+]
```

`rate` is the Bank of Russia key rate. `publication_date` is described as the
actual KFI publication date, while `use_date` is the official effective date of
the rate change. The source reports that KFI republishes CBRate daily with the
publication date advanced even when the central-bank rate changed earlier.
Consumers must therefore not interpret every publication as a new rate regime.
`time` uses an apparently copied order-book-state description and its precise
relationship to publication/effective time is unresolved.

### `t_fxcb`

```text
ulid FixedString(26) [+]
time DateTime64 [+]
symbol LowCardinality(String) [+]
lot_size Int32 [+]
fixing Decimal64(6) [+]
publication_date DateTime64 [+]
use_date DateTime64 [+]
capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
write_time DateTime64 [+]
```

`fixing` is the official FX rate for `lot_size` currency units. The source
contains an instruction to add `/` as the currency-pair separator; it is
unclear whether stored symbols already include it or require normalization.
Base/quote orientation, nominal currency, holiday publication rules and
correction behavior are absent.

### `t_ruonia`

```text
ulid FixedString(26) [+]
time DateTime64 [+]
symbol LowCardinality(String) [+]
tenor String                             -- reported: "", 1M, 3M, 6M
rate Decimal64(2) [+]
publication_date DateTime64 [+]
use_date DateTime64 [+]
capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
write_time DateTime64 [+]
```

The source describes `publication_date` as actual publication and `use_date`
as the start of rate applicability. It also describes `rate` as a “rate
exchange rate,” an apparent wording error. The meaning of an empty tenor,
tenor methodology, calendar and rate conventions are not defined.

### `t_index`

```text
ulid FixedString(26) [+]
time DateTime64 [+]                     -- mapped from UPD_TIME
symbol String [+]
rate Decimal64(2) [+]                   -- index price
publication_date DateTime64 [+]
use_date DateTime64 [+]
capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
write_time DateTime64 [+]
```

Index source/provider, currency, scale, return/price variant, calculation
methodology and revision policy are not documented. The supplied symbol example
was deliberately not retained.

## Shared KAP validity and ingestion fields

The five corporate/reference tables use a recurring pattern:

```text
ulid FixedString(26) [+]
time DateTime64 [+]                     -- KAP record change/update time
start_date DateTime64 [+]
end_date DateTime64                     -- required in corporation_action only
update_date DateTime64                  -- required in three reference tables
update_user String [+]
static_data_source_id String [+]
ctl_action String                       -- I=new, U=updated; required only in corporation_action
kafka_time DateTime64 [+]
write_time DateTime64 [+]
```

Requiredness differs by table and is detailed below. Validity interval endpoint
semantics, late corrections, deletion/tombstone handling, overlapping versions
and current-record selection are unresolved. Operational `update_user` values
must not be copied into this repository.

## `t_corporation_action`

Object-specific reported fields:

```text
code_value String [+]
corporate_action_id String [+]
action_type String [+]
instrument_id String [+]
value_string String
issuer_rusbonds_type String
message_type String
meeting_form String
action_id String [+]
action_date DateTime64
message_id Int64
disclosure_event_id Int64
disclosure_event_type_id Int64
disclosure_event_type String
disclosure_event_text String
disclosure_event_publish_date DateTime64
disclosure_agency_code String
meeting_date DateTime64
have_bids Boolean
have_dvca Boolean
have_prio Boolean
voiting_end_date DateTime64
event_ddln_date DateTime64
event_fix_date DateTime64
event_eff_date DateTime64
pay_date_plan DateTime64
note String
```

For this table `end_date` and `ctl_action` are marked required, while
`update_date` is not. The spelling `voiting_end_date` is retained as reported.
The relationship among `corporate_action_id`, string `action_id`, disclosure
IDs and message IDs is not defined. Free-text disclosure and note fields remain
outside value-level inventory.

## `t_corporation_event`

Object-specific reported fields:

```text
code_value String [+]
corporate_event_id String [+]
action_type String [+]
instrument_id String [+]
value_string String
instrument_rusbonds_type String
issuer_rusbonds_type String
dividend_currency String
default_type String
type_event String
type_operation String
action_id Int64 [+]
event_id Int64 [+]
execution String
event_period Decimal64(6)
begin_event_period DateTime64
event_date DateTime64
days_from_dist Decimal64(6)
event_total_vol Decimal64(6)
coupon_rate Decimal64(6)
coupon_period Decimal64(6)
begin_coupon_period DateTime64
end_coupon_period DateTime64
begin_order DateTime64
end_order DateTime64
fix_date DateTime64
ex_dividend_date DateTime64
buy_back_price Decimal64(6)
mty_part Decimal64(6)
pay_one_bond Decimal64(6)
pay_one_bond_frac Decimal64(6)
pay_one_security Decimal64(6)
money_flow_plan Decimal64(6)
money_flow_val Decimal64(6)
declared_pay_date_nominee DateTime64
mty_date DateTime64
offer_date DateTime64
pay_date DateTime64
real_pay_date DateTime64
instrument_type String
security_type String
listing_level Int64
type_type String
type_convertation String
coefficient Decimal64(6)
begin_conv_date DateTime64
end_conv_date DateTime64
convert_to_fintool_id String
default_id Decimal64(6)
default_date DateTime64
private_dist Boolean
protocol_date DateTime64
rate_date DateTime64
recommend_fix_date DateTime64
recommend_pay_one_security Decimal64(6)
recommend_pay_date DateTime64
recommend_pay_date_nominee DateTime64
recommend_rate_date DateTime64
note String
```

For this table `update_date` is marked required, while `end_date` and
`ctl_action` are not. The event contract mixes dividends, coupons, offers,
maturities, conversions and defaults. Monetary units, nominal basis, day-count,
period units, execution-status domain and event-type-specific field validity are
not defined. `default_id` is a decimal despite being described as an ID.

## Instrument parameter EAV model

### `t_instrument_data`

```text
instrument_data_id String [+]
instrument_id String [+]
instrument_data_type_id String [+]
value_string String
value_number Decimal64(6)
value_date DateTime64
```

### `t_instrument_data_type`

```text
instrument_data_type_id String [+]
instrument_data_type String [+]
instrument_data_type_name String [+]
description String
```

Both tables mark `update_date` required and leave `end_date` and `ctl_action`
without a `+` marker. Reference values are explicitly outside the page's scope.
The EAV contract does not specify whether exactly one value column is populated,
how its type is selected, whether multiple concurrent values are allowed, or
how parameter-type changes affect historical rows.

## Contract cautions

- Source `+`/blank markers are reported requiredness, not verified physical
  nullability.
- Timestamp precision and timezone are absent. Business event/effective,
  publication, KAP update, capture, Kafka and ClickHouse clocks must remain
  distinct in point-in-time work.
- Publication repetition in `t_cbrate` can create many rows for one effective
  rate; deduplication by value or latest write would destroy availability and
  revision history.
- Stable natural keys, source-ID namespaces and cross-table relationships are
  not established.
- Corporate-event rows are sparse by event type, but conditional field rules
  and controlled vocabularies are missing.
- `Decimal64(2)` rate precision may be intentional or truncated; it must not be
  silently upscaled or treated as adequate for every calculation.

## Verification priorities

1. Metadata-only DDL for exact types/nullability, engines, keys, partitions,
   TTL, dictionaries and distributed/local topology.
2. Establish timestamp clock domains and point-in-time selection using
   publication, effective/use, validity and ingestion dates without collapsing
   daily CBRate republications.
3. Resolve FX symbol formatting, rate/index units and conventions, tenor domain,
   `default_id` type and source spelling anomalies.
4. Define corporate action/event identity, event-type field matrix, update/
   deletion rules, validity endpoints and cross-table linkage.
5. Define EAV value-column exclusivity, type enforcement, parameter-version
   semantics and approved dictionaries.
6. Record coverage, freshness, retention, accountable owner and approved
   aggregate research or simulation use before dataset promotion.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
