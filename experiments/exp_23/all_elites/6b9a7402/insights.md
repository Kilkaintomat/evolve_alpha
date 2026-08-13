# Factor `6b9a7402` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`51e8dc94`; explore=`342929e0`; inspirations=`3db72cb8`, `0b4d1f2d`

## Why this mutation
I integrated an overnight gap anomaly to capture microstructure frictions and applied a more aggressive decay to the momentum component to reduce signal churn as suggested by turnover metrics. These modifications aim to broaden the alpha source while improving the RankICIR via reduced turnover regularizer impact.

## Insights used
- High signal turnover (121.3) significantly penalizes fitness. Factor autocorrelation is 0.748; increase the decay window of DECAYLINEAR(momentum, 120) and introduce a stronger smoothing filter to achieve autocorrelation > 0.9.
- Integrate a 'gap' component (Open/Prev Close) as an independent alpha. The current price_imbalance (Close/VWAP) mixes intraday levels; separating the overnight 'gap' anomaly captures distinct microstructure frictions.

## Concrete changes from the parent
1. **Introduced an overnight gap factor derived from log-returns of Open relative to the previous day's Close.** — Separating the overnight component from intraday price imbalance allows capturing distinct microstructure frictions, providing an independent source of alpha that complements existing trends.
2. **Increased the decay window on the momentum component from 120 to 252 bars and refined the liquidity filter.** — Longer decay windows improve rank autocorrelation and reduce daily turnover, which directly reduces the turnover regularizer and improves overall fitness stability.

