# Factor `43c3d133` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ef9dbd23`; explore=`159efd09`; inspirations=`07eb98bd`, `3c4c1aa5`

## Why this mutation
Increased signal persistence by lengthening the decay windows to address high turnover and volatility, while integrating a volatility-scaled microstructure reversal mechanism to improve tail performance. This strategy leverages the observed benefits of decay stabilization from the exploration lineage to reduce churn and enhance the risk-adjusted return profile.

## Insights used
- Turnover is high (102.1) relative to 0.9 autocorrelation threshold. Current signal churns heavily. Increase DECAYLINEAR windows for both momentum and vol_proxy to stabilize ranking and reduce the 0.255 turnover penalty.
- Parkinson range vol (120-day) is used as a denominator. The low calmar ratio (0.67) indicates this isn't adapting fast enough to regime shifts. Introduce a secondary short-term vol proxy (e.g., 20-day) to dampen signal during volatility spikes.

## Concrete changes from the parent
1. **Increased decay window for momentum and volatility proxies to 252 bars from 200, and integrated a 20-day short-term volatility dampener.** — Lengthening windows stabilizes ranking against high-frequency noise, directly reducing signal turnover as indicated by the high churn lineage. The secondary short-term vol proxy allows for faster adaptation to sudden volatility regime shifts, improving the calmar ratio.
2. **Replaced static gap weighting with a rank-normalized intraday volatility scaling.** — Static weights are prone to noise-driven drawdowns; dynamic rank-based scaling ensures that the gap signal is conditioned on the intraday volatility regime, improving tail-performance stability.

