# Factor `89f13900` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5c43acdd`; explore=`7f04dc93`; inspirations=`f741e897`, `e21a63bf`

## Why this mutation
The prior signal was overly sensitive and high-turnover (autocorr 0.837, turnover 93.9). I introduced a structural overhaul by incorporating VWAP-Close divergence and a 20-day momentum decay to improve signal persistence, while applying an FX regime filter to stabilize performance across market environments.

## Insights used
- strategy_mutation
- mechanism_extension
- parameter_tuning

## Concrete changes from the parent
1. **Integrated VWAP-Close divergence and macro-conditioned FX regime filtering to refine alpha.** — Replacing a pure volume-weighted volatility metric with microstructure-aware VWAP divergence captures mean-reversion anomalies more effectively while conditioning on currency regimes reduces sensitivity to market-wide macro shocks.
2. **Implemented a 20-day EMA temporal smoothing mechanism.** — By introducing a 20-bar decay, we address the rapid IC decay (1.0) and high turnover of the previous candidate, pushing the rank autocorrelation towards the 0.9 target and significantly reducing the turnover penalty.

