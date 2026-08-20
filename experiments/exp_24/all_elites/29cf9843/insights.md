# Factor `29cf9843` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`6225a488`; explore=`2f1c28af`; inspirations=`926bd9cd`, `f49455ab`

## Why this mutation
I am combining the volatility scaling and market neutrality from Parent 2 with structural enhancements to turnover and signal stability. By using DECAYLINEAR for temporal smoothing and VWAP-relative pricing instead of raw price movements, I expect to significantly lower the turnover penalty and improve the recency-weighted RankICIR.

## Insights used
- [turnover_optimization][fragile][medium]
- [signal_mechanism][neutral][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced simple price-volume momentum with a VWAP-relative anomaly signal smoothened by DECAYLINEAR.** — VWAP-relative price captures execution pressure and liquidity drift better than raw returns. Applying DECAYLINEAR directly addresses the high signal-turnover penalties observed in previous iterations by ensuring a more persistent and low-churn factor ranking.
2. **Integrated liquidity-weighted normalization using share turnover.** — Normalizing by turnover ratios ensures the factor does not overweight small, illiquid stocks that create noise. This makes the signal more consistent across different market capitalization regimes.

