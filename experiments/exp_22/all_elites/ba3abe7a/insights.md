# Factor `ba3abe7a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e0af1d09`; explore=`b83df515`; inspirations=`4070d689`, `c318abb5`

## Why this mutation
I am introducing a regime-switching mechanism based on RUONIA to dynamically modulate alpha, addressing the poor Martin ratio and performance inconsistency. By combining this with a Parkinson range volatility component and WMA smoothing, I expect to improve robustness against market regime shifts while controlling turnover.

## Insights used
- [strategy_mutation][beneficial][high]: Martin_recency (-3.016) is weak, indicating poor performance consistency across time. Incorporate a regime-switching coefficient using RUONIA or USDRUB changes to modulate the alpha_raw sign dynamically.
- [mechanism_expansion][neutral][high]: The current alpha lacks path quality metrics. Introduce a Parkinson Range volatility (high/low) or a distance-to-rolling-high factor to replace or complement the liq_pressure component for better structural alpha.
- [turnover_optimization][fragile][high]: Signal turnover (15.8) is high relative to the 10x target. Even with DECAYLINEAR(30), the alpha_raw components promote churn. Lower the lookback on volume_ma or reduce weight of rel_vol in alpha_raw initialization.

## Concrete changes from the parent
1. **Implemented a regime-switching coefficient using RUONIA trend to modulate alpha sign.** — Using a trailing 60-day trend of the risk-free rate (RUONIA) allows the strategy to adapt to interest rate regimes, which often drive systemic risk changes. This should stabilize performance across different macro cycles.
2. **Replaced liq_pressure with a Parkinson range volatility component (high/low).** — Parkinson range volatility is more robust than simple high/low ratios and captures intraday price range information, providing a better measure of structural volatility for alpha conditioning.
3. **Reduced smoothing window and replaced DECAYLINEAR with WMA for signal consistency.** — Weighted Moving Average (WMA) provides a cleaner smoothing than DECAYLINEAR for this specific factor combination, helping to reduce churn while keeping the signal responsive enough for the target turnover.

