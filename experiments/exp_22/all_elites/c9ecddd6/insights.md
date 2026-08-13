# Factor `c9ecddd6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e9350316`; explore=`9dad1680`; inspirations=`1870ab1e`, `5274a981`

## Why this mutation
Acting on the excessive turnover and signal lag of the parent (9dad1680), I introduce a liquidity-shock dampener and increase smoothing to improve the Martin recency and signal quality. By diversifying away from simple VWAP-deviation and utilizing a multi-frequency approach for momentum, I aim to lower style correlation and reduce the turnover penalty while retaining the responsive microstructure component.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Integrated a relative liquidity shock component (turnover / median_turnover_60) into the signal to capture regime-based liquidity anomalies.** — Adding direct turnover-based liquidity signals captures regime-dependent information not purely represented by price/vol, which helps improve signal robustness during high-volatility liquidity shocks.
2. **Increased DECAYLINEAR smoothing windows from 40 to 60 days on trend and gap components and introduced a liquidity-shock scaling factor.** — The high signal turnover (180.9) in the parent is a primary fitness inhibitor; increasing the integration window and smoothing the impact of liquidity spikes stabilizes the signal and reduces transaction costs.

