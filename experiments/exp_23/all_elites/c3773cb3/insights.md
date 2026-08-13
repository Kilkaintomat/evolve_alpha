# Factor `c3773cb3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7d7e9a87`; explore=`71884152`; inspirations=`d1e10707`, `bf6ef393`

## Why this mutation
This model blends the directional momentum logic of Parent 1 with microstructure information (VWAP/Close divergence) and volatility scaling to improve responsiveness. I replaced the fixed 60-day directional count with a decay-weighted VWAP-vs-Close divergence, scaled by trailing volatility, to dampen signals in noisy regimes.

## Insights used
- The factor is a slow-moving directional count (autocorr 0.98). Replace the raw directional count with a turnover-weighted version or volume-price interaction to improve responsiveness and reduce style correlation.
- The factor shows high MDD (0.51) and negative recent performance. Introduce a volatility-scaling term (e.g., divide by TS_STD of returns) to dampen signals in high-volatility regimes.
- Shift from pure price/volume rank-correlations to volume-price divergence signals, such as VWAP versus close price.

## Concrete changes from the parent
1. **Replaced the uniform directional trend count with a volatility-scaled divergence between close price and VWAP.** — Using VWAP-Close divergence introduces microstructure information that captures overextension better than simple directional movement alone. Scaling by volatility (TS_STD) helps mitigate the signal's impact during high-volatility periods, directly addressing the high MDD observed in the parent.
2. **Applied an exponential decay weight to the historical return divergence.** — Replacing the simple 60-bar TS_MEAN with DECAYLINEAR (halving the lookback window efficacy) provides more weight to recent information, improving the signal's decay horizon and reducing the reliance on stale trend data.

