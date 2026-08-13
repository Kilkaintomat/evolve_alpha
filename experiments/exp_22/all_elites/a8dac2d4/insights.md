# Factor `a8dac2d4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2bd60ade`; explore=`d824a586`; inspirations=`2d829e38`, `c09ca2de`

## Why this mutation
The parent program suffers from excessive signal turnover (261.4) and a high turnover regularizer penalty (0.654), masking its underlying IC skill. I introduced an Amihud-based liquidity factor to capture microstructure friction and extended signal decay windows to stabilize the ranking, thereby reducing churn and improving the turnover-adjusted fitness.

## Insights used
- [strategy_mutation][beneficial][high]
- [new_mechanism][beneficial][high]
- [policy_bias_optimization][fragile][high]

## Concrete changes from the parent
1. **Integrated an Amihud-style liquidity factor using volume-weighted price impact.** — Existing components were style-correlated with momentum; adding a micro-structure friction proxy like Amihud helps differentiate the alpha source and reduces reliance on noisy momentum trends.
2. **Increased signal decay windows to 120-bar linear decay.** — Excessive churn in the parent program (261.4 turnover) significantly eroded the net fitness. Extending the horizon of the composite signal reduces turnover, improving the net-of-cost performance.
3. **Replaced the 3-sigma clip with a 2-sigma cross-sectional winsorization.** — Given the volatility-scaled nature of the signal, tighter bounds reduce the impact of idiosyncratic daily outliers that often lead to transient, low-IC rank flips.

