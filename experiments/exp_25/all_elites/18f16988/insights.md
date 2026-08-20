# Factor `18f16988` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`f03adbcc`; explore=`41f17b6f`; inspirations=`9e5145f3`, `cd4c1b68`

## Why this mutation
I am combining microstructure-based price-VWAP divergence with a volume-conviction filter to capture mean-reversion, while introducing a 45-day DECAYLINEAR smoothing to balance signal responsiveness and turnover. This approach directly addresses the identified high turnover and style-cloning issues of the parent while improving the information horizon and rank consistency.

## Insights used
- The signal uses (Close-VWAP)/Close, which captures intraday mean-reversion. Incorporate overnight gaps (Close_t-1 to Open_t) to add a distinct mechanism outside pure intraday liquidity pressure.
- The Parkinson volatility normalizer is effective. Introduce a signed term, such as the correlation between returns and volume, to differentiate between bullish vs bearish liquidity-driven pressure.
- Implement an Amihud illiquidity measure (abs(ret)/value) as a cross-sectional overlay.

## Concrete changes from the parent
1. **Integrated an overnight gap component and volume-return correlation as signal precursors.** — Adding the overnight gap captures information missed by intraday signals, and volume-return correlation helps distinguish between liquidity-driven momentum vs mean-reverting pressure, reducing reliance on pure trend-following.
2. **Implemented an Amihud-style illiquidity penalty as a ZSCORE-based cross-sectional multiplier.** — Weighting by liquidity ensures the model avoids names with high microstructure friction, reducing slippage and improving the robustness of the selection series.

