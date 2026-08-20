# Factor `13a97e35` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`d1435f29`; explore=`7a0e14d5`; inspirations=`59f63c06`, `8e5c9d38`

## Why this mutation
This solution transitions from a discrete, high-turnover Boolean logic (derived from parent 2) to a continuous, rank-based mechanism that incorporates price-volume interaction (as suggested by insights). By replacing boolean comparisons with continuous Z-scored correlations and applying a decay-weighted smoothing, we expect to significantly improve both RankIC and signal stability.

## Insights used
- [strategy_mutation][harmful][high]: The current IMAX10 mechanism has high turnover (117.5) and weak recency-weighted consistency (Martin -1.726). Replace the 10-day lookback with a decay-weighted mechanism (e.g., DECAYLINEAR) to smooth signal volatility.
- [strategy_mutation][beneficial][high]: The factor relies solely on 'high' prices. Introduce price-volume interaction by combining the current IMAX with a volume-weighted anomaly, such as VWAP deviation (close/vwap - 1), to improve signal quality.
- [strategy_mutation][fragile][medium]: Current signal is raw price-based (high). Incorporate cross-sectional normalization using ZSCORE or SCALE after the IMAX operation to ensure the factor is cross-sectionally robust and centered.

## Concrete changes from the parent
1. **Replaced boolean signal logic with a continuous, rank-based interaction between price-volume correlation and intraday price deviation.** — Discrete boolean signals (e.g., lhs < rhs) create high turnover and unstable book weights. Moving to a continuous cross-sectional ranking (RANK) provides a smoother signal gradient and better aligns with the fitness metric.
2. **Introduced a VWAP-deviation component and applied DECAYLINEAR to the IMAX component to improve signal recency and stability.** — By incorporating VWAP deviation, the signal captures microstructure pressure. Decay-weighting the IMAX component reduces the sensitivity to outliers while maintaining the structural information of recent highs.
3. **Added cross-sectional normalization using ZSCORE to the final factor output.** — Cross-sectional scaling is essential for ensuring that the factor ranks stocks consistently across all cross-sections, which is critical for a long-only book that ranks stocks based on relative performance.

