# Factor `f013b837` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`769bd7b3`; explore=`c0574e5b`; inspirations=`82579af3`, `2e3ab6af`

## Why this mutation
This mutation implements a beta-neutral liquidity-adjusted volume-price interplay mechanism, replacing unstable cumulative price transforms with stable, cross-sectionally ranked microstructure metrics. It addresses excessive turnover and poor RankIC by incorporating longer-term volume-weighted price deviation (VWAP-close) and robust beta-neutralization.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_shift][beneficial][high]
- [parameter_tuning][fragile][medium]

## Concrete changes from the parent
1. **Implemented a beta-neutral, volume-price deviation factor that utilizes the rolling difference between VWAP and close price, normalized by volume.** — Replacing cumulative price-only logic with volume-price interaction (VWAP-close) captures microstructure anomalies like liquidity pressure and price discovery inefficiency, while beta-neutralization removes market-wide noise, improving RankIC stability.
2. **Replaced short-term (5-bar) thresholds with a smoothed (60-bar) rolling window for factor calculation.** — Expanding the window size reduces excessive signal churn (turnover reduction) and ensures that the factor captures more persistent market regimes rather than transient hourly noise.

