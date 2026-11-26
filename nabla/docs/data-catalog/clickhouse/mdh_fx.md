# ClickHouse database `mdh_fx`

Status: both tables and all six parameterized views are **reported** from
internal documentation; none has been observed from ClickHouse.

## Evidence and strict use boundary

The user supplied the documentation on 2026-09-08; the source page was last
edited 2025-09-02. No database query was run. Document-author identities,
example identifiers/timestamps, alert text, clients, users, books,
counterparties, liquidity providers and row values were intentionally omitted.
Physical DDL/view definitions, dependencies, cluster
placement, access, ownership, engines, keys, coverage, freshness, retention and
approved consumers remain unresolved.

These objects expose client order/trade activity, internal books and strategies,
user actions, counterparties/providers, markups and alert messages. This catalog
is schema-only. It does not authorize row sampling, identifier lookup,
cross-client/user analysis, export, reconstruction of trading behavior or live
trading use. Any value-level verification requires accountable data-owner,
privacy/compliance and security approval with a separately bounded query.

## Object index

| Object | Kind | Reported purpose |
|---|---|---|
| `t_salad_report_aggr` | table | daily MOEX FX turnover in USD equivalent |
| `t_trader_alert_history` | table | after-hours/weekend FX price-deviation alerts |
| `vw_efx_ex_client_trade` | parameterized view | EFX extractor client trades |
| `vw_efx_ex_client_order` | parameterized view | EFX extractor client-order updates |
| `vw_efx_ex_sor` | parameterized view | EFX extractor SOR executions |
| `vw_efx_ex_fads_standalone_trade` | parameterized view | client trades converted from Apama-core bases to EFX++ |
| `vw_efx_ex_fads_standalone_order` | parameterized view | client orders converted from Apama-core bases to EFX++ |
| `vw_efx_ex_sor_efx_plus_plus` | parameterized view | SOR executions converted from Apama-core bases to EFX++ |

All view examples use named `v_snapshot_start` and `v_snapshot_end` arguments.
Their parameter types, timezone coercion, endpoint inclusion, maximum range,
snapshot/vintage meaning and behavior for incomplete orders are not documented.

## `t_salad_report_aggr`

```text
ulid FixedString(26) [+]
date Date32 [+]
moex_turnover_usd Decimal [+]
source String [+]                     -- reported: OneTick, ClickHouse
write_time DateTime64(6, 'Europe/Moscow') [+]
```

The value is reported as full-trading-day MOEX currency-section turnover in USD
equivalent and feeds the SaladReport dashboard. ClickHouse conversion inputs
are reported as trades plus average level-1 cross prices from
`moex_fx.t_trade`, `moex_fx.t_order_book_flat` and
`efx_prices.t_order_book_flat_with_tenor`; see the
[MOEX FX](moex_fx.md) and [EFX prices](efx_prices.md) catalogs.

The exact `Decimal` precision/scale, trading-day/session boundary, source
precedence, OneTick equivalence, cross selection, time averaging, missing-cross
fallback, quote direction, triangulation, late data and recomputation/versioning
rules are absent. One row per `(date, source)` is only a candidate grain.

## `t_trader_alert_history`

```text
ulid FixedString(26) [+]
time DateTime64(6, 'Europe/Moscow') [+]
msg_id UInt64 [+]
msg_type LowCardinality(String) [+]
message String [+]
channel LowCardinality(String) [+]
capture_time DateTime64(6, 'Europe/Moscow') [+]
write_time DateTime64(6, 'Europe/Moscow') [+]
```

The service reportedly compares the last working day's 19:05 EFX++ trader
close with current FX-pair price outside working hours and records an alert when
the configured percentage threshold is exceeded. Reported message-type examples
cover monitoring lifecycle, price-check errors, missing closes and percentage
changes; channels include messaging and ClickHouse destinations.

`msg_id` resets or is scoped to the current working day, but that business date
is not a separate field. Pair, baseline/current prices, threshold, direction and
delivery status exist only implicitly or in free-form `message`. Alert text and
channel values remain outside value-level inventory.

## Client trade views

`vw_efx_ex_client_trade` and `vw_efx_ex_fads_standalone_trade` report the same
main shape; the standalone view additionally reports `extra_params String` with
unknown semantics.

```text
ulid FixedString(26) [+]
execute_timestamp DateTime64(6, 'Europe/Moscow') [+]
symbol LowCardinality(String) [+]
base_currency String
term_currency String
settlement_currency String
product String [+]                    -- SPOT, SWAP, FORWARD, OPT examples
side String [+]                       -- bank side: BUY or SELL
quantity_base_executed_near Decimal
quantity_term_executed_near Decimal
near_tenor String
far_tenor String
near_value_date Date32 [+]
far_value_date Date32
price_executed_near Decimal
price_executed_far Decimal
source String
type String
fixing_source String
fixing_date Date32
sub_status String
quoted_by String
quote_type String
tier String
is_reciprocal Bool
trader_price Decimal
strategy String
swap_points Decimal
client_account String
book String
trader_price_modified_by String
trader_price_modified_timestamp DateTime64(6,, 'Europe/Moscow')
efx_order_id Int64 [+]
client_order_id String [+]
execution_id Int64 [+]
amount_usd Float64 [+]
executed_amount_usd Float64 [+]
new_source String
mark_up_in_usd Float64 [+]
```

The malformed double comma in `DateTime64(6,, 'Europe/Moscow')` is retained
exactly as reported. Product-dependent near/far-leg applicability, decimal
precision/scale, bank-versus-client side interpretation, reciprocal quantity,
USD conversion timing, fixing, markup and trade-type rules require definition.

The reported, non-exhaustive `type` domain is:

| Code | Reported meaning |
|---|---|
| `E` | external-client initiated; may include certain inter-book flows |
| `I` | internal trades between central-unit portfolios |
| `O` | transfer of unhedged SOM volume to autohedger or manual book |
| `L` | internal-liquidity trades, including ILP matching |
| `D` | option/cash-delta hedging and certain EFX inter-book flows |
| `S` | inter-book flows between SOR and strategies |

These categories must not be simplified to client trades without an exhaustive
domain and approved population rule. Reported `strategy` examples are `CBR`,
`FOK`, `GTC`, `SOM` and `TWAP`.

`new_source` applies this reported normalization:

| Raw codes | Normalized source |
|---|---|
| `LUC2`, `BBG1` | Bloomberg |
| `LUC3` | EBS |
| `LUC5`, `LUC6` | NTPro |
| `LUC1`, `LUC7` | Integral |
| `LUC4` | FXALL |

The mapping's effective period, fallback for unknown codes and versioning are
not documented.

## Client order views

`vw_efx_ex_client_order` and `vw_efx_ex_fads_standalone_order` report the same
schema. The source does not mark `ulid` required. Their reported fields are:

```text
ulid FixedString(26)
time DateTime64(6, 'Europe/Moscow') [+]
submit_timestamp DateTime64(6, 'Europe/Moscow') [+]
symbol LowCardinality(String) [+]
base_currency String
term_currency String
currency String
settlement_currency String
product String [+]
side String [+]
order_price_near Decimal
order_price_far Decimal
order_base_quantity_near Decimal
order_term_quantity_near Decimal
order_base_quantity_far Decimal
order_term_quantity_far Decimal
qty_base_executed_near Decimal
qty_base_remaining_near Decimal
last_base_qty_executed_near Decimal
manual_amount Decimal
auto_amount Decimal
near_tenor String
far_tenor String
near_value_date Date32
far_value_date Date32
manual_book String
type String
avg_trd_price_executed_near Decimal
avg_price_executed_near Decimal
last_price_executed_near Decimal
last_trd_price_executed_near Decimal
state String
strategy String
strategy_state String
time_in_force String
fixing_date Date32
fixing_source String
executed_by String
extra_params String
allocation_number Bool
netting_option String
sub_status String
execution String
acceptance String
accepted_by String
gtc_cancel_timestamp DateTime64(6, 'Europe/Moscow')
session String
allocations String
tier String
is_final Bool
owner String
delivery_type String
transport String
message String
source String
client_account String
has_ilp_trade_id Bool
ilp_trade_id Int64 [+]
id String [+]
client_user_id String [+]
client_order_id String [+]
efx_order_id Int64 [+]
database_id String [+]
zri_check_id String [+]
amount_usd Float64 [+]
auto_amount_usd Float64 [+]
modified_date_time DateTime64(6, 'Europe/Moscow') [+]
new_source String
executed_amount_usd Float64 [+]
update_time DateTime64(6, 'Europe/Moscow') [+]
```

Rows describe successive order updates: executed/remaining and last-execution
quantities/prices are as of the represented update, and `is_final` flags a final
update. No update sequence, uniqueness/order rule, state transition graph,
cancel/replace identity or late-correction behavior is documented.

Reported examples include `GTD`, `GTC`, `FOK`, `DAY` and `TWAP` for
`time_in_force`; `Auto`/`Manual` for both execution and acceptance; and
`delivery_type` codes `0` for DVP/prepayment and `1` for free delivery. These
lists are not stated to be exhaustive or versioned.

`side` is generally described from the bank perspective but for TWAP from the
client perspective, so strategy-aware normalization is mandatory. The source
labels `allocation_number Bool` as an allocation identifier, an apparent
type/semantic conflict. `executed_by`, `accepted_by`, `owner`, `client_user_id`,
`client_account`, books, allocations and messages are restricted identifiers or
free text and remain outside value-level inventory.

## SOR execution views

`vw_efx_ex_sor` and `vw_efx_ex_sor_efx_plus_plus` report the same shape; the
second is described as conversion from Apama-core bases to EFX++.

```text
ulid FixedString(26) [+]
time_stamp DateTime64(6, 'Europe/Moscow') [+]
id Int64 [+]
amount Decimal
side Nullable(String)
rate Decimal
counter_party Nullable(String)
sending_time Nullable(DateTime64(6, 'Europe/Moscow'))
child_order_id Int64 [+]
exec_id String [+]
trade_id String [+]
transaction_time Nullable(DateTime64(6, 'Europe/Moscow'))
insert_date_time String [+]            -- reportedly always empty
modified_date_time String [+]          -- reportedly always empty
provider_name Nullable(String)
forward_point_adjustment Decimal
forward_points_adjustment Decimal
currency_pair LowCardinality(String) [+]
order_currency Nullable(String)
amount_usd Nullable(Float64)
```

`time_stamp` is external-venue execution time; `sending_time` is external-system
send time and `transaction_time` is trade creation time. The near-duplicate
`forward_point_adjustment` and `forward_points_adjustment` fields have identical
TOD/TOM adjustment descriptions; precedence or lineage is unknown. Provider and
counterparty values remain restricted.

## Cross-object contract cautions

- Source `+`/blank/`Nullable` notation is reported and does not establish full
  physical nullability or default behavior.
- Unscaled `Decimal` fields require exact DDL before arithmetic, comparison or
  serialization; `Float64` USD amounts/markups may introduce rounding drift.
- View output lacks explicit extraction/as-of timestamp, source version and
  correction ordering; parameter names alone do not prove point-in-time safety.
- Order, execution, trade and ILP IDs have multiple namespaces and no complete
  join cardinality or uniqueness contract.
- FADS “base conversion” lineage and equality/difference versus the ordinary
  EFX views are not specified; outputs must not be unioned or deduplicated by
  assumption.
- Derived USD amounts and SaladReport turnover lack FX conversion timestamp,
  cross-source precedence and reproducibility metadata.
- Client tiers, markup, strategies and manual intervention fields can reveal
  confidential commercial and employee behavior.

## Verification priorities

1. Metadata-only DDL/view definitions for exact decimals/nullability, engines,
   keys, dependencies, parameters and distributed/local topology.
2. Obtain accountable privacy/compliance/security approval and a field-level
   classification before any value query; keep identifiers/free text excluded.
3. Define parameter interval semantics, extraction vintage, update ordering,
   corrections and point-in-time-safe order/trade reconstruction.
4. Resolve malformed/duplicate timestamp and forward-adjustment fields,
   `allocation_number Bool`, empty timestamp strings and cross-ID joins.
5. Document USD conversion inputs/as-of rules, SaladReport recomputation and
   OneTick/ClickHouse reconciliation at aggregate-only granularity.
6. Record coverage, freshness, retention and approved downstream research or simulation use
   before dataset promotion.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
