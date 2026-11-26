# ClickHouse database `nfa`

Status: the schema is **reported** from internal documentation; it has not been
observed from ClickHouse.

## Evidence and use boundary

The user supplied the documentation on 2026-09-08; the source page was last
edited 2025-06-27. No ClickHouse or NFA website query was run. Document-author
identity and row values were intentionally omitted. Physical DDL, source URL,
collection logic, cluster placement, access, ownership, keys, coverage,
freshness, retention and approved consumers remain unresolved.

The source identifies NFA website data collected by the internal “Паук”
scraper. This catalog records schema metadata only and does not establish
website licensing, transformation fidelity or permission for research,
simulation, redistribution or trading use.

## `t_roisfix`

Reported purpose: RUONIA OIS fixing.

```text
ulid FixedString(26) [+]
time DateTime64 [+]
symbol String [+]                      -- reported constant: RUONIA
tenor String [+]
price Decimal64(6) [+]                 -- described as average price
kafka_time DateTime64 [+]
write_time DateTime64 [+]
```

`time` is scraper receipt time from the website. `kafka_time` and `write_time`
are Kafka and ClickHouse write times in MSK; their descriptions show
microsecond-formatted values, but the physical types do not declare precision
or timezone in the supplied page.

## Contract cautions

- Publication date, fixing/value date, official effective time and source
  revision time are absent; scraper receipt is not a safe substitute.
- `price` is described as an average price although the object is an OIS
  fixing. Unit, percent/decimal representation, sign, compounding, day-count,
  business-day and rounding conventions are unresolved.
- Tenor vocabulary, ordering, spot lag, maturity adjustment and calendar are
  not documented.
- A constant `symbol` does not establish uniqueness. Business grain, stable
  key, duplicate/republication behavior and `ulid` generation are unknown.
- No source-page/file identity, checksum, scrape-run ID, deletion marker or
  correction flag is reported.
- Source `+` markers are reported requiredness, not verified nullability.

## Verification priorities

1. Metadata-only DDL for exact timestamp types, nullability, engine, keys,
   partitions, TTL and distributed/local topology.
2. Identify the canonical NFA publication and methodology, source versioning,
   scraper transformation and approved rights without persisting source values.
3. Establish fixing/publication/value dates, revision behavior and a
   point-in-time-safe selection rule.
4. Define `price` unit and OIS conventions, tenor domain/calendar and rounding.
5. Record coverage, freshness, retention, accountable owner and approved
   aggregate research or simulation use before dataset promotion.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
