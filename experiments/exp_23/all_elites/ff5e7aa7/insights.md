# Factor `ff5e7aa7` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`b7dfa499`; explore=`bfa5593a`; inspirations=`065880c8`, `f32986a4`

## Why this mutation
This evolution refines the parent by strengthening the idiosyncratic residual-momentum mechanism while introducing a price-volume conviction signal to improve alpha extraction. By replacing noisy microstructure components with a smoother conviction filter, we reduce turnover while maintaining the high RankICIR observed in the parent, directly addressing the identified turnover and style-correlation issues.

## Insights used
- strategy_mutation: beneficial: high - Introduce a new mechanism: use the correlation between volume and price change (price-volume interplay) to detect institutional conviction, replacing part of the volatility-term structure scaling.
- strategy_mutation: beneficial: high - Lead-lag (resid_ret * mkt.shift(1)) is a high-alpha candidate. Increase its weight relative to the 252-day momentum to improve the information decay horizon (currently 39.8 bars).
- threshold_tuning: fragile: medium - The Parkinson volatility term structure (vol_short/vol_long) lacks a floor check. Add a cap to prevent extreme values when long-term volatility collapses.

## Concrete changes from the parent
1. **Introduced a rolling price-volume correlation as a conviction signal and integrated it into the alpha composite.** — Institutional conviction often manifests as correlation between high volume and price trends. This replaces noisy microstructure terms, adding a robust source of alpha that diversifies away from pure momentum.
2. **Capped the Parkinson volatility ratio and increased the lead-lag component's relative weight.** — Capping the ratio prevents signal explosion during periods of low long-term volatility, while increasing the lead-lag weight improves the signal's information persistence and short-term responsiveness.

