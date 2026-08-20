# Factor `76b8431e` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`0cdffd80`; explore=`653beeb9`; inspirations=`d6dca84c`, `2ab1da82`

## Why this mutation
The current factor suffers from excessive smoothness and poor residual return capture due to channel-momentum saturation. I am shifting the mechanism to a VWAP-deviation based microstructure signal, combined with an explicit beta-neutralization step to better align with the beta-residual forward return objective.

## Insights used
- Factor autocorr is 0.981, causing excessive turnover (35.2). Replace DECAYLINEAR smoothing with a shorter window or a non-linear thresholding mechanism to increase responsiveness while maintaining signal stability.
- Abnormal volume (v/EMA(v,60)) is a saturated family member. Replace with volume-weighted average price (VWAP) deviation: (close-vwap)/vwap to capture price-volume execution pressure instead of simple flow shocks.
- Explicitly subtract beta-residual component using REGBETA(ret, mkt_ret, 252) to improve the orthogonality of the signal.

## Concrete changes from the parent
1. **Transitioned from volatility-scaled channel momentum to a microstructure-based VWAP-deviation signal.** — VWAP-deviation captures intraday price-volume execution pressure, which is less crowded than channel-momentum signals and directly maps to microstructure anomalies.
2. **Implemented explicit beta-neutralization via REGBETA.** — Subtracting the market component improves the orthogonality of the signal to the index, directly addressing the negative b2_net_pnl observed in parents.
3. **Replaced DECAYLINEAR(10) smoothing with a shorter EMA(5) to increase signal agility.** — Increasing turnover sensitivity allows the factor to catch short-term microstructure shifts, reducing the autocorrelation that previously suppressed the RankIC.

