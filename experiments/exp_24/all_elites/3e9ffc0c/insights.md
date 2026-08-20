# Factor `3e9ffc0c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9058fe78`; explore=`33b7e603`; inspirations=`d491f6d2`, `ee1e5806`

## Why this mutation
The strategy incorporates a Brent crude price momentum component and a volatility-of-volatility adjustment to improve regime robustness and tail-risk management. By parameterizing the regime mask and isolating gap signals, the factor becomes more adaptive to market shifts, addressing the high-turnover/low-responsiveness issues in the parent.

## Insights used
- The signal is too sluggish (factor_autocorr_raw=0.998) due to the 150-day EMA. The decay is captured too slowly, hurting Martin ratio. Reduce EMA window to 60-90 days to improve responsiveness.
- The gap anomaly (open/close) is combined with long-term signals. It is likely too noisy for a slow-moving (120-bar decay) factor. Isolate gap signals into a faster-decaying alpha stream.
- Martin ratio is poor (-3.386) despite positive PnL. The strategy's drawdown profile is sensitive to recent shifts; introduce a volatility-of-volatility adjustment to the raw_signal to improve tail robustness.

## Concrete changes from the parent
1. **Introduced volatility-of-volatility normalization using rolling standard deviation of Parkinson range.** — This smooths signal intensity in periods of high volatility, protecting the strategy from noise-induced trades during market shocks, which improves overall tail-risk management.
2. **Decoupled overnight gap signals into a separate, lower-decay component.** — By applying a faster decay to the gap anomaly, we allow the signal to capture short-term information diffusion more effectively without contaminating the long-term trend components.
3. **Integrated Brent crude momentum to the macro regime filter.** — Brent crude is a key driver for the MOEX market; adding this exogenous signal increases the signal's contextual awareness of major macro-driven market regimes.

