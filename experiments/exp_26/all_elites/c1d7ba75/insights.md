# Factor `c1d7ba75` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`92e952aa`; explore=`c2df0cca`; inspirations=`0e39c4f6`, `2d3a2067`

## Why this mutation
This model addresses the high turnover and noise issues identified in the parent by replacing the hard-clipped Parkinson/Corwin-Schultz components with smoothed Z-score percentile scaling. I also introduced a 5-day reversal component to capture short-term microstructure friction and used a longer EMA window to dampen churn while preserving the predictive power of the overnight gap mechanism.

## Insights used
- [strategy_mutation][beneficial][high]
- [parameter_tuning][fragile][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced hard-clipped volatility and spread components with Z-score normalized percentile scaling.** — Hard clips are rigid and fail to adapt to regime-shifting market conditions. Percentile-based normalization (via ranking) ensures the signal remains robust to extreme volatility spikes, reducing outlier-driven churn.
2. **Integrated a 5-day return reversal term (TS_RANK of returns) into the additive composite.** — Integrating a mean-reverting signal provides a counterweight to the momentum-like overnight gap component, capturing short-term microstructure frictions that often cause reversals in liquid names.
3. **Increased EMA window lengths and unified smoothing parameters.** — Short decay horizons (e.g., 2.9 bars) lead to excessive turnover costs. Extending the EMA window provides a more stable estimate of structural trends, lowering signal turnover while maintaining predictive signal-to-noise.

