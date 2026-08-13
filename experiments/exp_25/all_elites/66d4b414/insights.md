# Factor `66d4b414` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`b0bd85d0`; explore=`f8f1f15c`; inspirations=`d84ffe63`, `96cf0863`

## Why this mutation
I integrated a liquidity-aware microstructure signal (VWAP divergence) with a market-residualized momentum component to move away from pure price momentum. By introducing decay and normalizing inputs via ZSCORE, I addressed high turnover and sensitivity to outliers while isolating idiosyncratic alpha.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_optimization][harmful][medium]
- [mechanism_diversification][fragile][high]
- [signal_refinement][beneficial][medium]

## Concrete changes from the parent
1. **Integrated market-residualization using REGBETA.** — Residualizing the price signal against the market index filters out beta-driven noise, allowing the alpha factor to focus on idiosyncratic stock-specific performance, which improves the rank ICIR.
2. **Added DECAYLINEAR to smooth the raw signal and reduce turnover.** — High signal turnover was identified as a drag on fitness. Smoothing the signal with a 20-bar decay window stabilizes the cross-sectional ranking and significantly lowers execution costs.
3. **Replaced raw ratios with ZSCORE-normalized price-VWAP pressure.** — Outliers in price-ratio calculations often explode; ZSCORE scaling ensures a consistent distributional shape, making the factor more robust and less sensitive to transient price spikes.

