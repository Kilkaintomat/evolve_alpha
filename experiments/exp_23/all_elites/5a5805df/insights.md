# Factor `5a5805df` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7a0e14d5`; explore=`f567db2b`; inspirations=`59f63c06`, `d1435f29`

## Why this mutation
The new mechanism combines price-volume divergence (relative turnover) with a liquidity-aware market beta filter to capture informed trading patterns. By replacing discrete boolean logic with continuous rank-normalized interactions and dampening with EMA, we optimize for both RankIC stability and turnover reduction.

## Insights used
- High signal turnover (95.4) drastically penalizes fitness (0.040). Replace binary boolean logic with continuous rank-based correlations or Z-scores to reduce churn and improve rank autocorrelation from 0.651.
- The current mechanism is a Boolean comparison which creates unstable, discrete signals. Use a signed power transform of the cross-sectional ranking to improve the RankIC (currently 0.0028).
- Explore liquidity-beta interactions by correlating volume with market returns (MKT_RET) instead of raw close prices to isolate informed trading flow from simple trend following.

## Concrete changes from the parent
1. **Replaced discrete boolean comparison with a continuous rank-normalized interaction of price-volume dynamics.** — Boolean logic creates choppy signals and high turnover; moving to continuous ranks allows for smoother ranking evolution and better capture of relative information.
2. **Introduced liquidity-beta interaction by correlating MKT_RET with relative turnover, then smoothing with EMA.** — Correlating liquidity with market returns isolates informed trading flow; the EMA smoothing suppresses high-frequency noise, directly addressing the turnover regularizer penalty.

