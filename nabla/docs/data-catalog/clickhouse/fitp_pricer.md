# ClickHouse database `fitp_pricer`

Status: all five schemas are **reported** from internal documentation; none has
been observed from ClickHouse.

## Evidence and use boundary

The user supplied the documentation on 2026-09-07; the source page was last
edited 2025-04-04. No database query was run. Document-author identities and
row examples were intentionally omitted. Physical DDL, cluster placement,
access, ownership, engines, keys, coverage, freshness, retention and approved
consumers remain unresolved.

Manual spreads, curve parameters, strategy identifiers and derived bond prices
are internal pricing logic. This inventory records schema metadata only; it
does not authorize value sampling, export, redistribution or trading use.

## Object index

| Table | Reported purpose |
|---|---|
| `t_bond_rr_calc` | pricer bid/offer values from user parameters |
| `t_curve` | OFZ yield-curve definition and points |
| `t_ns` | Nelson–Siegel curve parameters |
| `t_ofz_market` | `OFZ_Market` strategy prices |
| `t_ofz_model` | `OFZ_Model` price/yield/duration outputs |

Source `+`/`-` markers are retained as reported requiredness and are not treated
as verified physical nullability.

## `t_bond_rr_calc`

```text
ulid FixedString(26) [+]
time DateTime64 [+]
isin String [+]
bid_spread Decimal(18,6) [-]
offer_spread Decimal(18,6) [-]
bid Decimal(18,6) [-]
offer Decimal(18,6) [-]
strategy_id UInt32 [+]
send_time DateTime64 [+]
create_time DateTime64 [+]
update_time DateTime64 [+]
write_time DateTime64
```

`time` is collector receipt time in MSK. `send_time` is when FITP formed and
sent its response, explicitly not the event that changed the price.
`create_time` is calculation creation; `update_time` is the event that changed
the curve. Manual bid/offer spreads feed calculated purchase/sale prices, but
formula, units, curve snapshot and instrument conventions are absent.

## `t_curve`

```text
ulid FixedString(26) [+]
time DateTime64 [+]
id Int64 [+]
curve String [+]
item_index Int64 [+]
items_count Int64 [+]
isin String [+]
duration Decimal(18,6) [-]
yield Decimal(18,6) [-]
curve_create_time DateTime64 [+]
curve_update_time DateTime64 [+]
item_create_time DateTime64 [+]
item_update_time DateTime64 [+]
write_time DateTime64 [+]
```

Reported row shape flattens a curve and its point array:

- `item_index=0` describes the curve without a point;
- `item_index>0` describes a `CurveItem`, reportedly ordered by descending
  `updated_time` inside the array;
- `items_count` is the number of curve points;
- point coordinates are `duration` and Nelson–Siegel-optimized `yield`.

The exact row key is unresolved: `id`, curve version/time and `item_index` may
all participate. The source says curve creation initially matches `create_time`,
but no field named `create_time` exists in this table; likely intended
`curve_create_time`, not silently corrected. Point removals, reordered arrays,
duplicate versions and current-curve selection are undocumented.

## `t_ns`

```text
ulid FixedString(26) [+]
time DateTime64 [+]
b0 Decimal(18,6) [-]
b1 Decimal(18,6) [-]
b2 Decimal(18,6) [-]
tau Decimal(18,6) [-]
source String [+]
strategy_id uint32 [-]
update_time DateTime64 [+]
write_time DateTime64 [+]
```

Reported interpretation: `b0` controls the long end, `b0+b1` the short end,
`b2` curvature and `tau` the bend location. `source` may distinguish a trader
Excel macro from strategies. Lowercase `uint32` is retained as a source type
inconsistency. Curve identity/instrument universe, units, calibration objective,
constraints, optimizer/version and linkage to `t_curve` are missing.

## `t_ofz_market`

```text
ulid FixedString(26) [+]
time DateTime64(6,'Europe/Moscow') [+]
isin String [+]
mid Decimal64(6) [-]
ask Decimal64(6) [-]
bid Decimal64(6) [-]
strategy_id UInt32 [+]
send_time DateTime64(6,'Europe/Moscow') [+]
update_time DateTime64(6,'Europe/Moscow') [+]
write_time DateTime64(6,'Europe/Moscow') [+]
```

`mid` is described as fair price; bid/ask are sale/purchase prices.
`time` is message receipt in MSK, `send_time` gRPC send time and `update_time`
the `OFZModelItem` calculation time. Pricing side conventions and relationship
to `t_bond_rr_calc` are unverified.

## `t_ofz_model`

```text
ulid FixedString(26) [+]
time DateTime64(6,'Europe/Moscow') [+]
isin String [+]
mid Decimal64(6) [-]
mid_yield Decimal64(6) [-]
mac_dur Decimal64(6) [-]
mod_dur Decimal64(6) [-]
fitted_yield Decimal64(6) [-]
quote_price Decimal64(6) [-]
quote_yield Decimal64(6) [-]
strategy_id UInt32 [+]
send_time DateTime64(6,'Europe/Moscow') [+]
update_time DateTime64(6,'Europe/Moscow') [+]
write_time DateTime64(6,'Europe/Moscow') [+]
```

Outputs include fair price/yield, Macaulay and modified duration, fitted yield
and final quote price/yield. Reproduction requires but the source does not
provide cash flows, accrued interest, settlement date, day-count/compounding,
coupon/redemption treatment, curve/version, optimization method/version,
rounding or quote-side selection.

## Cross-table and point-in-time cautions

- `strategy_id` appears across pricing/model tables but its uniqueness scope
  and reference table are absent.
- `isin` identifies instruments, but instrument master, currency and valuation
  conventions are not linked.
- `time`, `send_time`, calculation create/update times and `write_time` are
  different clocks; selecting latest ingestion may leak later curve revisions.
- `t_curve` mixes parent curve rows and child point rows, so consumers must not
  average or count rows without `item_index` semantics.
- Decimal scale six establishes storage precision, not economic accuracy or
  quote tick size.
- No deletion/disable marker or correction/version rule is documented.

## Verification priorities

1. Metadata-only DDL for types, engines, keys, TTL and distributed/local
   topology; no pricing values in initial inventory.
2. Establish natural/version keys and point-array reconstruction for `t_curve`.
3. Record model and calibration versions, curve universe, objective,
   constraints and exact linkage among NS parameters, curve points and prices.
4. Define bond conventions and inputs needed to reproduce price, yield,
   duration and spread outputs.
5. Establish timezone/precision and point-in-time-safe ordering across event,
   calculation, send, collector and write times.
6. Record owner, entitlement, coverage, cadence, retention and approved
   aggregate-only downstream research or simulation use before dataset promotion.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
