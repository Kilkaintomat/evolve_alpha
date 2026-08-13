# Factor `3cae8a27` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7a12a7b6`; explore=`a5e18336`; inspirations=`2f18fde5`, `998bea36`

## Why this mutation
Acting on high signal_turnover_ann and high autocorrelation, I replaced the 40-bar linear decay with a dynamic volatility-adjusted decay window. I also introduced a non-linear interaction between VWAP pressure and institutionally-validated flow, replacing the rigid additive structure to improve tail sensitivity and reduce redundant trading.

## Insights used
- strategy_mutation
- parameter_tuning
- new_mechanism

## Concrete changes from the parent
1. **Replaced additive signal combination with non-linear interaction and introduced dynamic decay.** — Linear combinations often cancel signals; multiplicative interaction (pressure * sign(flow)) ensures we only bet on microstructure anomalies when confirmed by institutional flow. Dynamic decay windows help adapt to different market volatility regimes.
2. **Shortened primary flow correlation window and implemented volatility-adjusted liquidity gating.** — Shortening the window to 15 bars increases responsiveness to intraday institutional shifts. Replacing the rigid 120-day median with a volatility-adjusted measure ensures liquidity gating scales with current market stress.

