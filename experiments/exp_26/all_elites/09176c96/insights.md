# Factor `09176c96` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`9ebba314`; explore=`e14aa049`; inspirations=`39c17fc3`, `7fa2f275`

## Why this mutation
I am shifting the factor mechanism from simple price momentum toward microstructure-based liquidity and overnight behavior, which is currently underexploited in the current library. By using volatility-scaled intraday moves and liquidity-weighted residuals, I aim to improve the IC t-stat and reduce the high style correlation identified in the parent.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Introduced volatility-adjusted intraday momentum using Parkinson range.** — Normalizing returns by the high-low range (Parkinson volatility) effectively filters signal noise in volatile regimes, which is critical for making intraday momentum more robust.
2. **Integrated liquidity-weighting using ranked relative volume.** — Replacing raw volume ratios with TS_RANK(rel_vol, 60) prevents outlier liquidity events from skewing the cross-sectional ranking, leading to more stable factor exposure.
3. **Implemented explicit beta-neutralization before ranking.** — Subtracting a trailing 252-day beta-residual component ensures the alpha is stock-specific and not a proxy for market beta, directly improving the fitness of the beta-neutral book B2.

