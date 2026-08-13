# Factor `fdd691d9` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`a418a543`; explore=`042126ef`; inspirations=`fcc75cf5`, `f37bc735`

## Why this mutation
The current factor is too slow and heavily correlated with momentum, as indicated by high autocorrelation and style correlation. I am introducing an abnormal volume shock (relative to historical volume patterns) and an overnight gap component to capture short-term microstructure alpha, moving away from a purely momentum-based architecture.

## Insights used
- The factor relies heavily on 20-day momentum. Given 'style_max_corr' of 0.771, it is a momentum clone. Replace momentum with a price-volume interplay mechanism like VWAP-deviation or abnormal volume to decrease style correlation.
- Current signal is entirely price-based. Introduce an overnight gap component (open/close) vs intraday component to exploit the distinct return-generating properties of these trading sessions.
- Factor is nearly static (factor_autocorr_raw=0.999). It captures long-term trends but misses short-term alpha. Reduce the 60-day DECAYLINEAR smoothing window to increase signal responsiveness.

## Concrete changes from the parent
1. **Replaced simple momentum with a hybrid mechanism of overnight gaps and volume-weighted VWAP divergence.** — By combining the distinct informational content of the overnight gap with deviations from the VWAP (liquidity-weighted price), the factor gains sensitivity to intraday microstructure anomalies, reducing reliance on slow-moving momentum.
2. **Introduced an 'abnormal volume' shock component using ratio of recent volume to historical moving average.** — Abnormal volume serves as a proxy for institutional information flow; weighting the signal by this factor filters out noise and highlights price moves supported by actual liquidity participation.
3. **Reduced smoothing window length and used a more responsive decay mechanism.** — Decreasing the DECAYLINEAR window from 60 to 20 days directly addresses the 'static' nature of the previous generation, improving the signal's ability to decay and respond to short-term market reversals.

