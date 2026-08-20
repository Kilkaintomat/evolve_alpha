# Factor `4de9354a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`add72ed2`; explore=`626f90d2`; inspirations=`2d829e38`, `d824a586`

## Why this mutation
The prior structure was prone to excessive turnover and lacked tail-risk robustness. By replacing simple momentum with a decay-weighted trend and introducing an Amihud liquidity proxy, we improve both signal-to-noise ratio and structural diversity, directly addressing the turnover cost and martin_recency issues.

## Insights used
- Factor is overly slow (autocorr 0.943) leading to excessive turnover costs (16.5 bps). Replace the 60-day momentum with a faster, decay-weighted signal such as DECAYLINEAR(ret, 20).
- Negative martin_recency (-2.877) suggests poor tail-drawdown consistency. Introduce a vol-of-vol or range volatility (Parkinson) penalty to filter out unstable, high-variance stocks.
- Trend strength (RSQUARE_T) correlates with momentum. Introduce an Amihud liquidity proxy (turnover / abs(ret)) to differentiate the mechanism from pure momentum and improve style diversity.

## Concrete changes from the parent
1. **Replaced static 60-day momentum with a DECAYLINEAR(20) return signal to reduce lag and optimize turnover.** — High turnover metrics (66.0) were penalizing fitness. A faster, decay-weighted window reacts to recent returns more effectively without the stale memory of a 60-bar lookback.
2. **Introduced an Amihud illiquidity proxy (turnover / abs(ret)) as a cross-sectional filter.** — This differentiates the factor from pure momentum mechanisms and captures microstructure frictions that are less style-correlated, improving niche diversity.
3. **Added a Parkinson volatility penalty (LOG(high/low)^2) to filter out high-variance, unstable assets.** — Improving tail-drawdown consistency (martin_recency) requires penalizing stocks that exhibit extreme intraday range movements, which are often sources of poor risk-adjusted returns.

