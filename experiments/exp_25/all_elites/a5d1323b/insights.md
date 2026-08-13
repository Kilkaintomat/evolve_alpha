# Factor `a5d1323b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8244097e`; explore=`c566ba00`; inspirations=`c1e6987e`, `a1b6756c`

## Why this mutation
The previous mechanism suffered from high turnover and poor signal alignment due to excessive smoothing and inappropriate normalization. By shifting to a liquidity-adjusted, non-linear interaction approach, I aim to capture robust microstructure anomalies while minimizing churn and noise sensitivity.

## Insights used
- The signal turnover is excessive (249.5), causing a high turnover penalty (0.624). Increase the decay of the momentum and pressure components to favor longer-lived signals and improve the Martin ratio.
- Introduce liquidity-adjusted alpha by combining the existing terms with the Amihud illiquidity metric (daily return / turnover). This targets cross-sectional differences in microstructure risk that are currently ignored.
- Use volume as a rank-conditional filter instead of a raw scalar multiplier.

## Concrete changes from the parent
1. **Replaced high-turnover linear combinations with liquidity-adjusted alpha signals using the Amihud proxy, integrated with longer-window decay features.** — This change introduces a structural anomaly (liquidity-risk premium) that is less susceptible to noise than pure return-based momentum while enforcing a more sustainable trading horizon.
2. **Implemented a rank-conditional filter based on abnormal volume instead of raw scalar multiplication.** — Scalar volume multiplication often amplifies noise; rank-based conditional filters are more robust to extreme outliers and improve cross-sectional stability.

