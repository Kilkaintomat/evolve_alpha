# Factor `1fc5b2c9` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`b5e442a2`; explore=`9ece466a`; inspirations=`8d485223`, `f3b40d0f`

## Why this mutation
The liquidity drift mechanism was previously sluggish, as evidenced by the high autocorrelation. I replaced the 20-day sum with a 5-day slope to increase responsiveness and shifted to a relative FX vol measure to better capture regime-dependent liquidity stressors.

## Insights used
- strategy_mutation
- threshold_tuning
- strategy_mutation

## Concrete changes from the parent
1. **Replaced the 20-day rolling sum of residuals with a 5-bar slope (SLOPE_T) for idiosyncratic trend detection.** — The original sum was too slow to capture momentum breaks. A slope measure is more reactive, which should improve the RankIC and reduce the lag in signal updates.
2. **Replaced absolute FX volatility with a relative measure (FX_vol / 252-day mean).** — Absolute thresholding is brittle across different macro regimes. A relative measure normalizes the gating intensity based on local history, making it more robust.

