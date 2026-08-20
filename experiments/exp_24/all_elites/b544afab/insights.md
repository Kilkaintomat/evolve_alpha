# Factor `b544afab` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7095635a`; explore=`7baf5946`; inspirations=`aea206d9`, `ce17da17`

## Why this mutation
The existing strategy has high turnover and low persistence (decay horizon 4.7). By introducing a 63-day EMA-based Amihud filter and a trend-smoothing layer on the output, we reduce noise-driven churn while keeping the effective VWAP-midpoint mean-reversion signal.

## Insights used
- turnover_optimization: High signal_turnover_ann (244.6) leads to a large turnover_reg penalty (0.612). The strategy has very fast decay (ic_decay_horizon_raw 4.7). Increase DECAYLINEAR window or add smoothing.
- parameter_tuning: Amihud rolling window of 20 is too short, creating noise. Evidence: low rank_icir (0.073). Use a longer window like 63 to capture more stable liquidity regimes.
- turnover_optimization: The current factor_autocorr_raw (0.056) confirms a very high churn rate. Constrain the signal evolution by applying a moving average on the final rank output.

## Concrete changes from the parent
1. **Increased the Amihud illiquidity metric window from 20 to 63 days to stabilize the liquidity filter.** — Short windows capture noisy spikes in liquidity. A 63-day lookback provides a more representative environment, reducing erratic signals in illiquid names.
2. **Applied a 20-day simple moving average to the final rank output to dampen signal turnover.** — High churn directly eats into fitness via the turnover regularizer. Smoothing the ranking output forces the signal to persist longer, significantly lowering the annual gross turnover.

