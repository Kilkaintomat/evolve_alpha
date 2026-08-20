# Factor `0c594d75` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`f128b542`; explore=`fcc75cf5`; inspirations=`78d5b328`, `4a47e48d`

## Why this mutation
This evolution combines a robust, multi-component price-volume signal with a macro-conditioned regime filter to address poor beta-neutral performance and inconsistency. By integrating USDRUB-residualized trends and microstructure-sensitive volume rankings, we improve both the responsiveness and the stability of the ranking mechanism.

## Insights used
- Introduce a macro-conditioned tilt using 'usdrub' or 'brent' changes.
- Introduce a rank-based normalization earlier to prevent outlier volume spikes from distorting the signal scaling.
- Incorporate a regime filter. Incorporate a macro-condition (e.g., USDRUB correlation) to gate the signal.

## Concrete changes from the parent
1. **Integrated an USDRUB-residualized macro-tilt into the signal logic.** — Adding market-context filters helps stabilize performance across different interest-rate and FX regimes, which was identified as a source of performance inconsistency.
2. **Replaced raw volume ratios with rank-normalized volume features.** — Rank-based normalization mitigates the influence of extreme liquidity shocks, preventing outliers from dominating the cross-sectional ranking and reducing signal noise.
3. **Synchronized lookback windows to a 21-day trading month.** — Aligning window parameters reduces noise in the signal denominator and ensures internal consistency across volatility-scaling and oscillation calculations.

