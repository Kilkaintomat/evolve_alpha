# Factor `9ff08546` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`6ce2197e`; explore=`1d67e6ca`; inspirations=`04060a15`, `613ded6d`

## Why this mutation
Combining microstructure features (Corwin-Schultz spread) with volatility-normalized momentum to capture liquidity-driven alpha while maintaining stability. The use of ZSCORE instead of RANK preserves relative strength information, and the extended DECAYLINEAR window addresses high signal turnover, aligning with parent 2's potential while correcting its responsiveness issues.

## Insights used
- The current factor (SLOPE of mean close) is a high-correlation momentum clone (style_max_corr=0.81). It captures slow trends but overlaps with existing momentum factors, causing library crowding.
- Factor lacks microstructure features. Introduce 'Corwin-Schultz' spread or 'Amihud' liquidity ratio to supplement momentum/reversal signals, as style_max_corr is neutral (0.495).
- Signal turnover (42.9) is excessive. Current smoothing (DECAYLINEAR 60) is insufficient to constrain rank churn. Increase DECAYLINEAR window to 120-180 to reduce turnover regularizer penalty.

## Concrete changes from the parent
1. **Integrated Corwin-Schultz spread proxy as a microstructure signal; specifically calculated using rolling mean of log-squared high/low ratios.** — Microstructure frictions provide non-price information that reduces correlation with traditional momentum factors, addressing the 'style_max_corr' crowding issue.
2. **Increased signal smoothing window from 60 to 180 bars using DECAYLINEAR; switched final output normalization from RANK to ZSCORE.** — Smoothing reduces signal turnover and regularizer penalties (improving Martin ratio), while ZSCORE preserves the relative strength of alpha across the cross-section compared to the ordinal RANK.

