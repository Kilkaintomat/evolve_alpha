# Factor `3311ee17` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a6e03cea`; explore=`01f41464`; inspirations=`41b2adb7`, `da23dc52`

## Why this mutation
The signal was suffering from excessive turnover and high-frequency spread noise, causing a degradation in PnL despite high IC. By increasing the EMA smoothing window to 40 and introducing a volume-weighted Amihud-style illiquidity measure to condition the spread, we align the signal with more persistent microstructure frictions and significantly reduce churn.

## Insights used
- [strategy_mutation][beneficial][high]
- [signal_refinement][beneficial][high]
- [liquidity_tuning][beneficial][medium]

## Concrete changes from the parent
1. **Increased EMA smoothing window from 10 to 40 days to curb signal volatility and turnover.** — High turnover (89.9) erodes PnL; longer smoothing horizons filter out microstructure noise and focus on persistent liquidity-based inefficiencies.
2. **Integrated a volume-weighted Amihud illiquidity metric into the spread-based mechanism.** — Combining Corwin-Schultz spread estimates with volume-weighted price impact captures more robust market impact frictions, improving the alpha's structural validity.

