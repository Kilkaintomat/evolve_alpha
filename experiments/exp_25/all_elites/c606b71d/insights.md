# Factor `c606b71d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a701c9bd`; explore=`1b57c0c3`; inspirations=`1b347e06`, `4a4408bd`

## Why this mutation
Used Parent 2's microstructure logic while improving turnover and risk-adjusted performance by introducing volatility-scaled normalization and liquidity-based filtering. This addresses the high turnover and noise-sensitivity identified in the lineage.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_expansion][beneficial][high]
- [parameter_tuning][rigid][medium]

## Concrete changes from the parent
1. **Integrated volatility-scaling to the overnight gap and intraday pressure signals using a 21-day TS_STD, replacing static normalization.** — This prevents high-beta or high-volatility names from disproportionately driving the cross-sectional ranking during noise-heavy periods, improving stability.
2. **Added an Amihud-style illiquidity penalty by filtering out names with low volume-relative-to-price-impact.** — This reduces exposure to stocks with high execution costs, which currently penalizes our return through turnover and slippage.
3. **Reduced EMA smoothing window to 15 bars and replaced the 40-bar EMA used in Parent 2.** — Aligns the signal persistence with the observed 22-bar information decay horizon to capture alpha before it dissipates, while lower lookback avoids excessive lag.

