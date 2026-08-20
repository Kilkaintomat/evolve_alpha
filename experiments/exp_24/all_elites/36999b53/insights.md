# Factor `36999b53` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e083dec7`; explore=`ba181412`; inspirations=`19db83bc`, `8c1a9881`

## Why this mutation
This evolution synthesizes high-performing components from recent parent candidates while implementing a rank-based microstructure filter to reduce signal noise and stabilize the cross-sectional ranking. By replacing brittle volatility-based dampeners with robust rank-based normalization and incorporating a macro-tilt, I expect improved risk-adjusted performance and reduced sensitivity to market stress.

## Insights used
- The regime_mask using market returns is weakly correlated with cross-sectional alpha. Replace mkt_ret with a liquid sector rotation or macro factor like USDRUB trend to gain style diversity.
- Introduce a new microstructure mechanism: Amihud liquidity or Corwin-Schultz spread estimates. Currently, the signal ignores transaction cost efficiency, which is vital for the 50-name cross-section.
- Factor autocorrelation (0.893) is slightly below the 0.9 threshold, driving excessive turnover (25.0). Increase DECAYLINEAR windows to 360/540 to stabilize rankings and reduce the turnover regularizer penalty.

## Concrete changes from the parent
1. **Integrated a liquidity-adjusted microstructure filter using volume-scaled return volatility to penalize transaction-cost-inefficient names.** — High-turnover strategies are penalized by the simulator; filtering for liquidity-challenged names ensures the factor remains robust against execution costs while capturing microstructure anomalies.
2. **Switched from a short-window volatility dampener to a long-window (540-bar) DECAYLINEAR persistence filter.** — Extending the smoothing window directly stabilizes the signal ranking and reduces churn, targeting the observed turnover penalty and improving the RankICIR by aligning with the recency metric.
3. **Replaced market-return-based regime masking with a USDRUB-trend macro factor.** — Market-beta masking often removes the alpha we seek to capture; shifting to an exogenous macro signal (USDRUB) provides a less correlated, more robust conditioning mechanism for regime shifts.

