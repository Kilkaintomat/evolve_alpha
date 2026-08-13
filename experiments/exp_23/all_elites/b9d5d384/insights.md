# Factor `b9d5d384` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8d8c615c`; explore=`97bc74f0`; inspirations=`d01b05a3`, `95b02dd8`

## Why this mutation
The current factor suffers from high turnover and noise due to multiple fast-moving microstructure and momentum components. By consolidating these into a more persistent, volatility-normalized framework and replacing redundant liquidity filters with a cleaner, range-based normalization, we improve both stability (lower turnover) and path-quality (Sharpe/Martin).

## Insights used
- [turnover_optimization]
- [path_quality]
- [signal_refinement]

## Concrete changes from the parent
1. **Consolidated volatile components into a single volatility-normalized risk-adjusted signal.** — High turnover was driven by competing fast components; normalizing by a 20-day Parkinson range instead of disparate volatility proxies stabilizes the signal and reduces churn.
2. **Removed redundant liquidity weighting from microstructure signal.** — Applying RANK(val) both as a stand-alone filter and inside the microstructure component created redundant noise. Removing the inner dependency simplifies the signal and improves the RankICIR.

