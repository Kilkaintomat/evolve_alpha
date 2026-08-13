# Factor `fc6242a1` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`e6e8cf89`; explore=`d19b26f9`; inspirations=`b8eb7054`, `35f2aa02`

## Why this mutation
This mutation stabilizes the signal by replacing the binary Amihud filter with a smoother, cross-sectional weighting function and integrating BRENT oil returns to improve macro-regime adaptability. These changes directly address the high signal turnover and recency-weighted Martin ratio issues identified in the lineage.

## Insights used
- [strategy_mutation][beneficial][high]: High turnover (169.9) is eroding fitness. Current autocorr (0.472) is too low for a momentum-based signal. Increase decay windows or add a smoothing EMA to stabilize signal churn.
- [strategy_mutation][beneficial][high]: The macro-tilt uses USDRUB volatility; however, the model ignores BRENT oil prices which are structurally linked to the Russian market. Integrate BRENT price-relative momentum to improve regime adaptability.
- [strategy_mutation][beneficial][medium]: The Amihud liquidity filter is binary-ranked. Consider an exponential interaction between liquidity and momentum to ensure that alpha capture is prioritized in the most liquid names during high-volatility regimes.

## Concrete changes from the parent
1. **Replaced binary Amihud filter with a continuous sigmoid-based liquidity weight to dampen ranking churn.** — Binary filters create abrupt entry/exit signals that increase turnover. A continuous weighting allows for smoother asset allocation and better management of position churn.
2. **Integrated BRENT price momentum into the macro-tilt regime adjustment.** — Since the economy is structurally linked to oil prices, incorporating BRENT returns provides a more robust regime-adaptive signal than USDRUB volatility alone.

