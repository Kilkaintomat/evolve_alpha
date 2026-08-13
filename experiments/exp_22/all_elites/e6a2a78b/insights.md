# Factor `e6a2a78b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0cdffd80`; explore=`fa22de3e`; inspirations=`d6dca84c`, `9e59c094`

## Why this mutation
The signal currently suffers from high autocorrelation and poor residual performance, suggesting a captured 'momentum-at-any-cost' bias. I replace the static price channel with a dynamic Corwin-Schultz spread proxy to capture microstructure frictions and apply normalization to improve signal agility.

## Insights used
- [strategy_mutation][beneficial][high]
- [threshold_tuning][rigid][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced the 20-day price channel with a 5-day Corwin-Schultz spread proxy (high/low ratios).** — Corwin-Schultz spread measures liquidity-driven price dispersion, providing a more robust signal for residual performance than price channels which are prone to trend-following crowding.
2. **Reduced EMA and correlation lookback windows from 20 days to 5 days.** — Shorter windows increase signal responsiveness to liquidity shocks in the MOEX market, addressing the high factor autocorrelation and turnover drag observed in the parent.

