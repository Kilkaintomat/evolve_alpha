# ClickHouse `efx`: deduplication and compatibility views

Status: all 20 view contracts are **reported** from an internal documentation
continuation supplied on 2026-09-07. Its source-page date was not included.
None has been observed from ClickHouse.

This page extends the [main `efx` catalog](efx.md). No query was run; examples,
personal/client/account values and configuration values were omitted. Physical
definitions, implementation kind, dependencies, access, coverage, freshness
and approved consumers remain unresolved.

## Restricted-data boundary

A view does not relax the controls of its source table. Client trades, deposit
RFQs/trades/orders, client tiers, client-specific prices, strategy/risk config,
accounts, user identities, free text and transaction IDs remain schema-only.
Do not sample rows, export values or calculate identifier cardinalities without
explicit owner/privacy/security authorization and output review.

## Object index

| View | Reported source/purpose |
|---|---|
| `vw_autohedger_config_wo_double` | deduplicate `t_autohedger_config` |
| `vw_autohedger_strategy_default_config_wo_double` | deduplicate `t_autohedger_strategy_default_config` |
| `vw_calendar_date_no_duplicates` | deduplicate currency calendar |
| `vw_client_trade_no_duplicates` | deduplicate `t_client_trade` |
| `vw_core_price_filtered_no_duplicates` | deduplicate core-price configuration |
| `vw_currency_no_duplicates` | deduplicate currency/calendar mapping |
| `vw_deposit_rfq_no_duplicates` | deduplicate deposit RFQ history |
| `vw_deposit_trade_no_duplicates` | deduplicate deposit trades |
| `vw_fads_client_tier_no_duplicates` | deduplicate client tier mapping |
| `vw_fads_deposit_order_no_duplicates` | deduplicate FADS deposit orders |
| `vw_fads_deposit_pricing_tod_no_duplicates` | deduplicate TOD client/tier pricing |
| `vw_fads_deposit_rfq_no_duplicates` | deduplicate interbank-credit RFQs |
| `vw_fads_deposit_trade_no_duplicates` | deduplicate FADS deposit trades |
| `vw_fads_deposit_pricing_no_duplicates` | deduplicate client/tier deposit pricing |
| `vw_market_states_config_tier_wo_double` | remove collector-restart duplicates |
| `vw_market_states_config_wo_double` | remove collector-restart duplicates |
| `vw_market_states_expert_wo_double` | remove collector-restart duplicates |
| `vw_market_state_wo_double` | remove collector-restart duplicates |
| `vw_rfs_rfq_quote_with_state_int` | RFQ lifecycle plus numeric state compatibility |
| `vw_fads_standalone_trade_no_duplicates` | deduplicate FADS standalone trades |

The inconsistent suffixes `no_duplicates` and `wo_double` are retained. They
do not establish identical implementation semantics.

## Parameter contract

All reported views are parameterized by `start_time` and `end_time`. Most
sections type `start_time` as `DateTime64` and `end_time` as `String`; the four
market-state `wo_double` views type both as `String`. The RFQ state-compatibility
section shows no parameters or bounded call signature.

Timezone, precision, inclusive/exclusive endpoints, default timezone parsing,
maximum range and empty/null behavior are absent. One standalone-trade example
omits the `efx.` database qualifier. Examples were not retained because they do
not prove the physical call interface.

## Deduplication contract gap

The page says these views remove duplicates, and specifically attributes
market-state duplicates to daily technical collector shutdown. It does not
state:

- the duplicate partition key;
- whether equality covers all business fields or selected identifiers;
- the ordering column used to select a survivor;
- whether late corrections are retained;
- whether `core_source` is part of identity;
- whether the interval filter runs before or after deduplication;
- whether results are stable across replicas and query executions.

Therefore these views are not yet approved for point-in-time research,
current-state reconstruction or audit reporting. `ulid` remains in their
reported outputs, so “deduplication” clearly does not simply mean equality over
every returned column.

## Mirrored schema families

The dedup views largely reproduce the source schemas already catalogued in
[the operational EFX page](efx.md):

- autohedger/default configuration exposes currency, AH/SOM/SOR strategy IDs,
  active/display state, thresholds, sizing percentages, timeout, target
  position and update identity;
- calendar/currency views expose working-day and settlement/yield conventions;
- client/deposit/FADS views expose the same products, sides, prices/rates,
  quantities, lifecycle status, client/account/user fields and transaction IDs;
- pricing views expose manual and Highway bid/offer values, Boolean weights,
  client/tier/tenor/volume dimensions;
- market-state views expose Ping-Pong/indicative controls, tier relaxation,
  expert/Highway source configuration and update identities;
- the standalone-trade view exposes FX/MM/metal quantities, prices, value
  dates, booking/routing, aggregation, account/session and order/trade IDs.

Types and field names are retained from their base contracts, including
Cyrillic `с` in `base_сurrency`, `term_сurrency` or `settlement_сurrency` where
present. No view is assumed to repair a base-schema ambiguity.

## `vw_rfs_rfq_quote_with_state_int`

This compatibility view reportedly mirrors `t_rfs_rfq_quote` and restores the
numeric OneTick-style state alongside ClickHouse `state_description`.
Documented mapping:

```text
0 No state; 1 Requested; 2 Picked Up; 3 Quoted; 4 Rejected
5 Executed; 6 Cancelled; 7 RFS quoted; 8 Expired
9 Order rejected; 10 Off; 11 No Response
12 Client Cancelled; 13 Client Cancelled Before Quote
other -> Undefined value
```

The prose says the added field is `state_int`, but the schema lists `state
Int8`. The base/source sections elsewhere type `state_description` as `Int32`
while describing an Enum/string display. Exact physical types and names are
unresolved.

The view retains RFQ product/tenor/value dates, amounts, forward points,
expiry/TTL, credit and Zeus checks, RFQ reason, books, tier, client/account,
user message, allocation, request/order IDs and source metadata. These remain
restricted. It also repeats the conflicting `product_type` mapping in which
both codes 1 and 4 mean SPOT.

## Source-specific cautions

- `vw_fads_deposit_rfq_no_duplicates` appears in database `efx`, whereas its
  earlier base-table section was labelled `efx_t.fads_deposit_rfq`; source
  dependency and database name are unresolved.
- Several views carry fields marked planned or retired in their base-table
  documentation. Presence in a reported view schema does not prove deployment.
- “No duplicates” does not mean one row per business entity unless the key,
  version and deletion/cancellation rules are established.
- Configuration views can leak current execution thresholds even without user
  identifiers; their values remain restricted.

## Verification priorities

1. Metadata-only `SHOW CREATE TABLE` for all 20 views to establish physical
   existence, parameter syntax, dependencies and exact output types.
2. Review dedup expressions and ordering without executing the views or
   exposing restricted constants/values.
3. Establish interval filter order, boundary/timezone behavior and whether a
   pre-window version is required for as-of state.
4. Confirm the RFQ `state_int`/`state` name and Enum-to-number mapping.
5. Resolve the `efx` versus `efx_t` dependency for FADS deposit RFQs.
6. Obtain owner/privacy/security approval before any bounded value-level
   duplicate test, especially for client, order/trade and configuration views.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
