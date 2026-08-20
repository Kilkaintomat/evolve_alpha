# Factor `ae0de154` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`286ad8c7`; explore=`595e7fa7`; inspirations=`bad3242a`, `88f744ca`

## Why this mutation
I have reinforced the signal by replacing the noisy 3-day Corwin-Schultz spread with a more robust Parkinson-range volatility measure to capture structural liquidity suppression. Furthermore, I introduced a rank-based normalization to ensure cross-sectional stationarity and integrated a trend-quality filter (R-squared) to prioritize stable trends over volatile drifts, effectively addressing the consistency issues seen in previous iterations.

## Insights used
- [strategy_mutation] (beneficial) (medium): The 3-day Corwin-Schultz spread proxy is noisy. Substitute this with a 20-day range-based volatility measure (Parkinson Range) to capture structural liquidity suppression rather than transient microstructure noise.
- [strategy_mutation] (beneficial) (medium): Add a new mechanism: 'Trend Quality' using the R-squared of the 60-day price return. Multiply the momentum component by this score to prioritize high-conviction trends over volatile price drifts.
- [policy_bias_optimization] (fragile) (medium): The current alpha combines ZSCORE, RANK, and raw values. Map all components to RANK before combining to ensure cross-sectional stationarity and prevent one extreme outlier from dominating the rank order.

## Concrete changes from the parent
1. **Replaced high-frequency microstructure spread with a range-based volatility measure; specifically substituted the 3-day Corwin-Schultz spread with a 20-day Parkinson range (log(high/low)^2).** — High-frequency microstructure proxies like Corwin-Schultz can be extremely noisy in daily bar data. Parkinson range is a more stable proxy for price discovery and execution friction, leading to a more consistent ranking.
2. **Integrated an R-squared trend-quality filter for momentum components; specifically multiplied the momentum signal by the RSQUARE_T of 60-day price returns.** — Filtering by trend R-squared ensures that the momentum signal is only active when price movement is persistent rather than erratic, significantly improving the 'Trend Quality' and reducing participation in noisy price reversals.
3. **Standardized all signal components to RANK space before final combination; ensured that every input to raw_signal is a result of a RANK operation.** — Mixing raw values, ZSCOREs, and RANKs leads to scaling instability where one component dominates the cross-section. Mapping every component to RANK ensures uniform impact regardless of the signal's original magnitude.

