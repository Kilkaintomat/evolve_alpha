# Factor `417f1e84` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b0ef07e3`; explore=`a53577e8`; inspirations=`8245d43b`, `1463e8b4`

## Why this mutation
Increased the smoothing decay window to reduce turnover and align with the observed decay horizon, while replacing the unstable turnover-ratio divisor with a more robust liquidity-median-relative turnover to improve signal quality.

## Insights used
- Turnover regularizer is high (signal_turnover_ann=40.4). Reduce reliance on noisy turnover_ratio by using a more stable liquidity proxy like the 60-bar median turnover to improve the turnover_reg penalty.
- The 12-bar DECAYLINEAR smoothing is likely too responsive, causing high signal turnover. Increase the decay window to 20-30 bars to align with the 0.942 rank autocorrelation and stabilize the long-only book.

## Concrete changes from the parent
1. **Replaced the raw turnover-ratio divisor with a relative turnover measure (turnover / 60-bar median turnover).** — This mitigates the sensitivity to outliers and illiquid spikes, providing a more stable liquidity-relative scaling factor that reduces noise in the signal.
2. **Increased the DECAYLINEAR window from 12 to 30 bars.** — Extending the smoothing window reduces signal turnover and better reflects the observed 28.2-bar information decay horizon, improving the turnover regularizer penalty.

