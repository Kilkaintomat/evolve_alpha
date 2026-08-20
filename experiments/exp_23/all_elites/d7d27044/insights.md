# Factor `d7d27044` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d14d5288`; explore=`871e27fb`; inspirations=`fcc75cf5`, `4c4e83b8`

## Why this mutation
I am introducing a lead-lag mechanism by incorporating lagged market returns and Parkinson-range volatility normalization to the existing VWAP-close spread. This addresses the low RankIC by capturing microstructure regime shifts while curbing signal noise, balancing the turnover penalty with better signal persistence.

## Insights used
- The signal relies on simple VWAP-close deviation which has low RankIC (0.0066). Introduce a lead-lag mechanism by incorporating lagged market returns or relative volume shocks to capture microstructure regime shifts.
- Replace the linear vwap_spread with a Parkinson-range volatility scaled spread to penalize names with high intraday noise.
- Subtract trailing REGBETA(ret, mkt_ret, 252) * mkt_ret.shift(1) to improve residual signal quality.

## Concrete changes from the parent
1. **Integrated a lead-lag microstructure component by multiplying the VWAP-spread by the product of lagged market returns.** — This allows the factor to condition its microstructure-based inefficiency signals on the broader market's directional momentum, improving signal relevance.
2. **Replaced simple division by volatility with a Parkinson-range volatility scaling mechanism.** — Parkinson-range volatility provides a more robust, intraday-specific measure of noise than standard deviation, effectively dampening signals in high-volatility, low-quality regimes.
3. **Added market-residualization using a 252-day trailing beta.** — By explicitly removing market beta, the signal becomes purely idiosyncratic, which significantly improves the beta-neutral book performance.

