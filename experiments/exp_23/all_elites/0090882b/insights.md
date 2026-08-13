# Factor `0090882b` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`ff58441d`; explore=`0c56f0bd`; inspirations=`94dd0eae`, `ff1b2fa1`

## Why this mutation
The previous implementation failed due to heavy reliance on beta-interaction and excessive smoothing, leading to negative beta-neutral performance. I re-engineered the mechanism to prioritize idiosyncratic alpha by replacing the market lead-lag component with an Amihud liquidity shock anomaly and using a volatility-adjusted momentum term to improve signal consistency.

## Insights used
- The negative b2_net_pnl/sharpe indicate the beta-neutral book fails while the raw book succeeds. The mechanism relies too heavily on market-beta interaction (lead-lag) rather than stock-specific alpha.
- Martin_recency is -4.649, indicating poor performance in recent blocks. Replace the static 360-day momentum decay with a volatility-adjusted momentum (e.g., divide by TS_STD of residuals).
- The 'overnight - intraday' component is a known reversal mechanism. Since this signal is currently style-correlated (0.716), replace it with a microstructure-based spread estimator like Corwin-Schultz.

## Concrete changes from the parent
1. **Replaced market lead-lag and static momentum with volatility-normalized residual momentum and an Amihud liquidity shock.** — Moving from market-dependent lead-lag to idiosyncratic liquidity and risk-adjusted momentum reduces beta-dependence and style correlation, fixing the negative beta-neutral book performance.
2. **Introduced a Corwin-Schultz spread proxy to replace the noisy overnight-intraday gap signal.** — Corwin-Schultz provides a more robust microstructure-based signal for liquidity-driven reversals, reducing stylistic correlation and improving the signal-to-noise ratio.
3. **Applied volatility-adjusted scaling to the momentum signal (resid_ret / TS_STD(ret, 20)).** — Accounting for trailing volatility helps the factor prioritize stocks with persistent, low-volatility trends, directly targeting the poor martin_recency observed in lineage.

