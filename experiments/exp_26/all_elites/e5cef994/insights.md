# Factor `e5cef994` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`41b2adb7`; explore=`8216f0c1`; inspirations=`99f1e5af`, `3075352a`

## Why this mutation
The signal turnover is currently excessive at 128.0, and the low rank autocorrelation suggests noise-driven trading. By increasing the DECAYLINEAR window to 252 bars and replacing the noisy Parkinson range scaling with a more stable, macro-conditioned USDRUB trend gate, I expect to improve signal persistence and reduce the turnover regularizer penalty.

## Insights used
- turnover_reduction
- strategy_mutation
- feature_engineering

## Concrete changes from the parent
1. **Increased the signal smoothing lookback window from 126 to 252 bars using DECAYLINEAR.** — Longer smoothing filters out high-frequency microstructure noise, which is critical for reducing turnover in a high-churn signal and improving the rank autocorrelation towards the target 0.9+ range.
2. **Replaced Parkinson local volatility scaling with a USDRUB-trend macro regime gate.** — Macro-conditioning provides a structural reason for signal decay, whereas local vol scaling was failing to stabilize the alpha. This should improve the consistency of performance across different market regimes (Martin recency).

