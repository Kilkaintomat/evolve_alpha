# Factor `fff1818e` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`891667bd`; explore=`2a91a6ad`; inspirations=`55bc28fd`, `77157663`

## Why this mutation
The current model suffers from high turnover and sensitivity to volatility spikes, as evidenced by the high signal_turnover_ann and negative martin_recency. By refining the trend-momentum mechanism to include a more robust volatility-conviction gate and increasing decay persistence, we aim to stabilize the signal and minimize regularizer penalties while maintaining the proven momentum-reversion hybrid structure.

## Insights used
- Factor exhibits high turnover (182.9) and low autocorrelation (0.55), hurting net PnL. Increase decay periods in DECAYLINEAR and use longer-term SMA for vol_gate to stabilize the signal and reduce turnover regularizer penalty.
- The microstructure component (close/vwap-1) provides a useful hedge but is currently static. Introduce a dynamic scaling factor based on the 60-day turnover ratio to differentiate between high and low liquidity regimes.
- The Parkinson volatility gate currently scales the signal linearly. Given the negative martin_recency (-2.691), consider a non-linear or threshold-based gate to penalize extreme high-volatility regimes more aggressively.

## Concrete changes from the parent
1. **Increased the persistence of the momentum signal by extending the DECAYLINEAR window from 60 to 120 days and replacing the simple volume-ratio with a smoothed conviction-weighted return.** — Extending the decay horizon reduces signal noise and churn, addressing the excessive signal_turnover_ann (182.9) identified in the lineage, which is essential for improving the net_pnl after turnover costs.
2. **Implemented a non-linear liquidity-scaled threshold gate for the Parkinson volatility component, specifically dampening signals in both high-volatility and low-liquidity regimes.** — Combining Parkinson-vol with turnover-ratio liquidity gating forces the signal to avoid unstable, high-transaction-cost regimes, directly addressing the negative Martin ratio and tail-risk issues.

