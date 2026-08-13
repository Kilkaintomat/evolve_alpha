# Factor `321e787d` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`fdc0d2b1`; explore=`bd6c82fe`; inspirations=`daebda2b`, `d0474f9f`

## Why this mutation
The existing factor suffers from severe style crowding (style_max_corr=0.967) as a pure momentum clone. This mutation breaks the reliance on simple residual momentum by introducing an Amihud-based liquidity anomaly and a volume-price divergence signal to capture microstructure-driven information, diversifying the mechanism away from pure momentum.

## Insights used
- The factor correlates highly with canonical styles (style_max_corr=0.837). Introduce cross-sectional lead-lag signals or volume-price divergence (e.g., CORR(volume, ret)) to reduce style crowding.
- The factor relies on simple residual momentum. To gain library diversity, replace momentum with a liquidity-based anomaly like Amihud Illiquidity or volume-price divergence.
- The interaction (momentum * volume_norm) is standard. Try non-linear interaction terms or log-scaling of volume to better capture extreme microstructure regimes.

## Concrete changes from the parent
1. **Implemented an Amihud-based illiquidity signal and volume-price divergence, replacing simple residual momentum.** — Moving to liquidity-based metrics (Amihud and volume-price divergence) targets microstructure anomalies that are distinct from standard momentum-based approaches, helping to reduce library crowding.
2. **Introduced non-linear volume normalization using log-scaling to mitigate extreme outliers.** — Daily turnover ratios often contain significant outliers; log-scaling stabilizes the input, preventing extreme volume days from disproportionately dominating the ranking.
3. **Reduced smoothing window from 150 to 90 days to balance signal decay and responsiveness.** — A 150-day window was excessively slow (autocorr=0.999); 90 days provides better reactivity to market shifts while maintaining manageable turnover.

