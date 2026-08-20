# Factor `e6e8cf89` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c710e37a`; explore=`f90fb3e0`; inspirations=`d32b8de0`, `8890559a`

## Why this mutation
The refined strategy addresses the identified high-turnover weakness by extending decay horizons and replacing noisy volatility scaling with a persistence-weighted Parkinson range volatility. A macro-conditioned tilt towards USDRUB volatility is added to enhance regime-awareness and reduce the style correlation, effectively diversifying the mechanism.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_diversification][rigid][medium]
- [risk_adjustment][fragile][high]

## Concrete changes from the parent
1. **Increased signal smoothing decay windows from 60 to 180 days.** — Extending the decay horizon directly combats high signal turnover and improves rank stability by filtering out transitory microstructure noise, which is critical given the penalty on turnover.
2. **Implemented macro-regime filtering using rolling USDRUB volatility.** — By scaling signals inversely to macro volatility, the factor dampens positions during unstable regimes, improving performance consistency (Martin ratio) and reducing style correlation to local market momentum.
3. **Introduced a trend-persistence weighting to Parkinson-range volatility.** — Replacing simple EMA volatility with a persistence-weighted measure ensures that the signal is scaled by the reliability of the price movement, creating a more robust risk-adjustment mechanism.

