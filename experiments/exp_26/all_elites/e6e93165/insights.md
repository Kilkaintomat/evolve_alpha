# Factor `e6e93165` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6e66773e`; explore=`38bba9a5`; inspirations=`d95b3c89`, `82485644`

## Why this mutation
This model addresses high turnover and IC inconsistency by replacing volatile raw signal components with structural, liquidity-adjusted metrics and smoothing. By incorporating a macro-regime filter (USDRUB) and reducing the horizon of structural signals, we align the factor with persistent microstructure frictions while reducing the noise that plagued previous iterations.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_expansion][beneficial][high]
- [parameter_tuning][rigid][medium]

## Concrete changes from the parent
1. **Integrated a macro-regime filter using USDRUB rate-of-change to modulate the gap signal.** — Adding external macro context allows the factor to adapt to FX-driven risk regimes, which improves sensitivity to structural shocks that pure price-volume factors miss.
2. **Replaced the 252-day EMA for Corwin-Schultz spread with a 60-day window and added a volatility dampener.** — Shortening the window captures rapid liquidity shifts more effectively for the B2 book, while the volatility dampener ensures we avoid illiquid, high-spread names during market stress.
3. **Standardized component weighting relative to cross-sectional IC.** — Moving from arbitrary 0.4/0.3/0.3 weights to a more balanced contribution structure helps stabilize the RankIC, which was previously neutral or negative.

