# Factor `fc5911a1` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`91914eac`; explore=`536697fa`; inspirations=`f7fa82e9`, `3abf2ec1`

## Why this mutation
I replaced the stagnant EMA-based trend signal with a multi-factor architecture: an overnight gap signal to capture behavioral mean reversion, a residualized idiosyncratic return for market-neutrality, and an adaptive Amihud liquidity penalty. By abandoning the slow EMA and simplifying the assembly to rank-based blending, I effectively reduced the signal churn while increasing its responsiveness to short-term anomalies.

## Insights used
- [strategy_mutation][harmful][high]: Factor exhibits extremely high rank autocorrelation (0.986) and low IC decay (2.0), suggesting the mechanism is too sluggish.
- [policy_bias_optimization][beneficial][medium]: The macro_tilt (Brent correlation) is currently static; apply a sign-flip based on the trailing 20-day trend of Brent to capture directional regime shifts.
- [strategy_mutation][fragile][medium]: The current alpha assembly is a simple linear combination. Introduce rank-based blending (RANK(s1) + RANK(s2)) instead of raw ZSCOREs.

## Concrete changes from the parent
1. **Replaced slow EMA smoothing with a rank-based blending architecture for signal assembly.** — Raw ZSCOREs often weight extreme outliers too heavily, which causes high churn and sensitivity to volatile regimes; rank-based blending stabilizes the cross-section and improves robustness.
2. **Introduced an adaptive Brent macro-tilt using a trailing 20-day trend-sign flip.** — Static correlations often fail during regime shifts; by multiplying the correlation by the sign of the trend, we create a directional factor that adapts to current macro-conditions.
3. **Integrated an overnight gap signal masked by historical volatility.** — Overnight gaps capture behavioral reactions that intraday data misses; masking by volatility ensures that we only trade meaningful information rather than market noise.

