# Factor `1d3dfb05` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7d7e9a87`; explore=`85385215`; inspirations=`d1e10707`, `a56fcc4b`

## Why this mutation
This model blends the high-persistence directional count mechanism from Parent 1 with microstructure features (overnight gaps and volume-price interplay) to enhance responsiveness and reduce style correlation. By applying a DECAYLINEAR smoothing filter and a volatility-dampening term, we mitigate the high MDD and low recency performance while keeping the turnover regularizer under control.

## Insights used
- The factor is a slow-moving directional count (autocorr 0.98). Replace the raw directional count with a turnover-weighted version or volume-price interaction to improve responsiveness and reduce style correlation.
- The signal decay horizon is 40 bars, suggesting redundant information in the 60-day window. Reduce the lookback window or introduce a decay factor (DECAYLINEAR) to improve recency weights.
- The factor shows high MDD (0.51) and negative recent performance. Introduce a volatility-scaling term (e.g., divide by TS_STD of returns) to dampen signals in high-volatility regimes.

## Concrete changes from the parent
1. **Introduced a decay-weighted directional count combined with volatility normalization.** — Replacing a simple moving average with DECAYLINEAR improves the recency weight of the signal. Dividing by TS_STD provides a structural buffer against volatile regimes, directly addressing the observed high MDD.
2. **Incorporate volume and turnover into the signal strength.** — Integrating volume-based conviction weights helps the ranking favor price movements backed by capital flows rather than idiosyncratic noise, reducing the correlation with pure momentum styles.

