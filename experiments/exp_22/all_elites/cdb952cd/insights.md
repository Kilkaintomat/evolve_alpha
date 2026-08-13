# Factor `cdb952cd` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`41b434bf`; explore=`445c179b`; inspirations=`5c9da624`, `1437b029`

## Why this mutation
I am combining the trend-following prowess of the high-performing parent with a more responsive, liquid microstructure mechanism derived from the exploration lineage. The shift to a continuous USDRUB trend and a shorter volatility dampener will stabilize regime transitions and improve risk-capping, addressing the identified weaknesses in turnover and drawdown control.

## Insights used
- [strategy_mutation] (beneficial) (high): The signal has high factor_autocorr_raw (0.942) and signal_turnover_ann (59.2), leading to excessive turnover costs. Shift from deep 63-day trend persistence to shorter-term (10-21 day) decay to reduce churn.
- [policy_bias_optimization] (fragile) (medium): The usd_regime multiplier is binary (-1 or 1). This introduces hard regime-switching volatility. Replace with a continuous sigmoid or tanh mapping of USDRUB trend to smooth state transitions.
- [threshold_tuning] (rigid) (medium): The vol_dampener uses EMA(park, 63). The slow response to volatility spikes hinders MDD (0.501) control. Shorten EMA window to 20-30 days to improve responsive risk-capping.

## Concrete changes from the parent
1. **Replaced binary regime switching with a continuous tanh-based trend signal and shortened the volatility dampening window.** — Binary regime gates create artificial performance jumps and increase turnover during transition periods; tanh provides a smooth, amplitude-limited transition that is more robust to noise. Shortening the risk-capping window creates a more responsive drawdown control.
2. **Increased signal decay and normalization using cross-sectional Z-scores to balance trend persistence against turnover.** — Z-score normalization ensures that disparate alpha components have similar magnitudes before combination, preventing single noisy components from dominating the signal. Reducing the lookback window of the trend component reduces the lag in information capture, optimizing for the 10-21 day horizon.

