# Factor `9c92034e` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`9c8935ff`; explore=`2ca0f34e`; inspirations=`38f1218d`, `35f2aa02`

## Why this mutation
I am combining the microstructure-based cost penalty from the parent with a new, more responsive 60-day liquidity gate and a non-linear volatility regime adjuster. This balances the need for style independence with the requirement for robust, regime-aware adaptation to improve the Martin recency and consistency.

## Insights used
- strategy_mutation: The factor relies heavily on residual momentum (fitness_core 2.80). Given the style_max_corr of 0.712, it is crowding the momentum niche. Shift towards microstructure-based alpha to improve style independence.
- mechanism_design: The Parkinson regime gate (vol_proxy) uses a linear ZSCORE clip. Non-linear scaling (e.g., sigmoid or power functions) on volatility regimes may better dampen noise during high-volatility, low-alpha periods.
- liquidity_gate: The amihud_rel gate is currently static. Replace the 252-day quantile with a shorter, more responsive window (e.g., 60-day) to better filter out names undergoing rapid liquidity decay.

## Concrete changes from the parent
1. **Replaced linear ZSCORE-based volatility clipping with a non-linear sigmoid-style scaling for the regime gate.** — Linear clipping creates sharp boundaries that can induce spurious signal churn; a sigmoid-based dampener allows for smoother transition into risk-off states, improving signal stability in volatile market conditions.
2. **Switched from a 252-day static liquidity gate to a 60-day rolling Amihud quantile.** — Liquidity regimes evolve faster than 252 days; a shorter, adaptive window ensures the filter remains relevant to current market depth, reducing noise from stale liquidity measurements.
3. **Increased the weighting of the microstructure spread proxy relative to momentum.** — By tilting the factor towards microstructure cost-avoidance, we reduce direct momentum crowding and gain unique information from order-book friction, helping to lower style_max_corr.

