# Factor `fb42616f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a1ae36e8`; explore=`2046a81c`; inspirations=`41c23d0e`, `630512e3`

## Why this mutation
I addressed the high turnover and weak information decay by implementing a 252-day EMA smoothing and replacing the volatile Corwin-Schultz estimator with a robust Amihud liquidity impact measure. This structural shift aims to improve the rank autocorrelation and stabilize the beta-neutral book performance as per the identified insights.

## Insights used
- The signal decay is too fast (ic_decay_horizon_raw=1.0) despite EMA(60) smoothing. The current mechanism relies on rank-based pressure which is too volatile.
- Factor turnover (16.1x) is too high given the regularizer penalty. Increase the EMA smoothing window for 'raw_signal' from 60 to 120-200 to lower signal turnover and align better with the target 10x range.
- Factor lacks a structural anomaly signal. Integrate an Amihud-style liquidity measure (abs(ret) / value) to penalize high-turnover junk stocks that inflate the short leg's borrow costs.

## Concrete changes from the parent
1. **Replaced the volatile Corwin-Schultz spread estimator with a 20-day median Amihud liquidity impact measure (abs(ret) / value).** — The Corwin-Schultz estimator was overly sensitive to daily noise; the Amihud measure provides a more robust estimate of liquidity frictions, directly addressing the need for structural anomaly signals.
2. **Increased the primary signal EMA smoothing window from 120 to 252 days.** — Extending the smoothing window significantly reduces signal churn and turnover costs, helping to align the factor with the target 10x annual turnover range.

