# ClickHouse database `quanta`

Status: all three logical schemas are **reported** from internal documentation;
none has been observed from ClickHouse. The exact smart-skew object name is
**unresolved**.

## Evidence and strict use boundary

The user supplied the documentation on 2026-09-08; the source page was last
edited 2025-11-20. No database query was run. Document-author identities,
example identifiers, instruments, timestamps, signal/model values and comments
were intentionally omitted. Physical DDL, cluster placement, access, ownership,
engines, keys, coverage, freshness, retention and approved consumers remain
unresolved.

Model signals, pricing outputs and client-profile parameters are confidential
alpha/commercial data. This catalog records schema metadata only and does not
authorize value sampling, ranking models or clients, model reverse engineering,
export, redistribution or trading use. Any value-level verification requires
accountable model/data-owner, privacy/compliance and security approval.

## Object index

| Reported object | Purpose | Naming status |
|---|---|---|
| `t_smart_skew_signal` | smart-skew market-microstructure predictions | page title |
| `t_smart_skew_signals` | same | database-qualified heading |
| `t__smart_skew_signal` | same | inner table heading with double underscore |
| `t_pricing_model` | outputs from multiple pricing models | consistent |
| `t_values` | QuantClientProfile integral parameters | consistent |

The first three rows appear to describe one logical contract, not three proven
physical tables. No canonical name is selected until metadata verification.

## Smart-skew signal contract

```text
ulid FixedString(26) [required]
time_signal DateTime64(6) [required]
symbol String [required]
signal_name String [required]
signal_value Decimal(18,15) [required]
price Decimal(18,6) [required]
kafka_time DateTime64(6) [required]
write_time DateTime64(6) [required]
```

`time_signal` is model signal-formation time, `kafka_time` Kafka write time and
`write_time` ClickHouse write time; descriptions say MSK, but the physical types
shown do not include a timezone parameter. `signal_value` is the final model
prediction. Its direction, scale/range, target, horizon, calibration and
decision threshold are absent.

`price` is described as bond price, while the supplied example symbol had an FX
market/pair form. The example is not retained, but the cross-asset semantic
conflict is. Price source, side/mid convention, currency, scale and observation
time are unknown.

## `t_pricing_model`

```text
ulid FixedString(26) [+]
time DateTime64(6) [+]
symbol String [+]
model_name String [+]
ask Decimal128(10) [+]
bid Decimal128(10) [+]
comment String [+]
write_time DateTime64(6) [+]
```

The page describes `ask` as purchase price and `bid` as sale price. Whose
perspective this represents is not stated, so consumers must not silently apply
market-standard side semantics. `time` is described only as “time”; model
calculation/as-of time versus publication time is unresolved. Required free-text
`comment` values remain outside inventory.

Model version, parameters, input-data vintage, instrument universe, output
currency/unit, stale/invalid markers and correction/supersession rules are not
documented. There is no separate Kafka/capture timestamp.

## `t_values`

```text
ulid FixedString(26) [+]
time DateTime64(6) [+]
name String [+]
value String [+]
type String [+]
write_time DateTime64(6) [+]
```

`time` is parameter update time. `name`, `value` and `type` describe an integral
QuantClientProfile parameter, but the profile/client scope, type vocabulary,
value serialization, units, validation and effective interval are absent.
Parameter values are confidential and remain outside value-level inventory.

## Cross-object contract cautions

- Source uses `Да` and `+` as requiredness markers; neither establishes exact
  physical nullability or default behavior.
- Timestamp descriptions say MSK but `DateTime64(6)` lacks an explicit timezone;
  ingestion/session timezone behavior requires verification.
- No stable business grain is defined. `ulid` is a record identifier, not enough
  to select the latest signal, model output or parameter as of a decision time.
- Model ID/version, feature/input vintage, code/config lineage and deployment
  instance are absent from both prediction/output tables.
- `Float` is avoided, but decimal precision alone does not define economic units,
  rounding or comparability between instruments/models.
- No correction, deletion, invalidation, backfill or late-arrival contract is
  documented.

## Verification priorities

1. Metadata-only database/object listing and DDL to resolve the smart-skew name,
   exact types/timezones, nullability, engine, keys, partitions and TTL.
2. Obtain model/data-owner, privacy/compliance and approved-use classification
   before any row query; keep signals, client parameters and comments excluded.
3. Define signal target/direction/horizon/calibration, price source/as-of/side
   and model version/input-data lineage.
4. Define pricing side perspective, output units/currency and validity/status/
   supersession rules.
5. Define QuantClientProfile scope, parameter type/value schema, effective-time
   semantics and history/current-state selection.
6. Record coverage, freshness, retention and approved aggregate evaluation use
   before dataset promotion.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
