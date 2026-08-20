# Factor `e2237077` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`36fa4cd4`; explore=`f5bb2227`; inspirations=`545eb70b`, `2027f066`

## Why this mutation
I am introducing a liquidity-aware mechanism to filter noisy price-volume divergence signals, directly addressing the high turnover and information decay issues identified. By incorporating an Amihud-liquidity factor scaling alongside a refined regime mask that includes exogenous macro (USDRUB) stability, I expect to improve signal quality and reduce unnecessary churn in line with the identified turnover optimization targets.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_expansion][beneficial][high]
- [regime_adaptation][beneficial][medium]

## Concrete changes from the parent
1. **Integrated an Amihud liquidity filter to dampen signals based on stock illiquidity; specifically, computed a 252-day mean of absolute returns over value turnover.** — This liquidity filter suppresses signals from stocks prone to noise-driven price swings, which should improve the signal-to-noise ratio and net PnL, directly addressing the high ic_decay_horizon sensitivity.
2. **Expanded the regime mask to include USDRUB macro trend stability.** — Adding a macro-regime component (USDRUB trend volatility) helps the factor adapt to exogenous market shocks, improving stability during periods where market momentum is unreliable.
3. **Increased the smoothing horizon and adjusted smoothing mechanics to reduce turnover.** — By transitioning towards a longer-horizon EMA for the final signal synthesis, I aim to lower signal autocorrelation and reduce turnover costs, aligning with the target of improving fitness through reduced regularizers.

