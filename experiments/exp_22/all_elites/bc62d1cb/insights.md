# Factor `bc62d1cb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7b871320`; explore=`286e54e2`; inspirations=`92c58a5c`, `8d378185`

## Why this mutation
The current model suffers from excessive noise and high turnover. By increasing the smoothing window and integrating an Amihud-based liquidity filter, I aim to suppress high-frequency noise and prioritize liquidity-aware signals, which should stabilize performance and reduce the turnover regularizer penalty.

## Insights used
- High turnover (109.5) and poor recency performance (martin_recency: -5.03) suggest the signal is too noisy. Increase the smoothing decay (e.g., from 5 to 20) to suppress high-frequency noise.
- Introduce an Amihud illiquidity factor as a conditional volume filter. Current volume normalization is simple; conditioning on liquidity states improves robustness against microstructure noise in smaller caps.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 5 to 21 bars to reduce signal churn and noise-driven turnover.** — High churn significantly penalizes fitness through the turnover regularizer. A longer smoothing window acts as a low-pass filter, retaining the persistent alpha component while damping transient noise.
2. **Integrated an Amihud illiquidity-based volume filter to condition the overnight sentiment component.** — Simple volume normalization is prone to microstructure noise. Using Amihud illiquidity as a condition ensures the sentiment signal is only trusted when liquidity conditions are robust, filtering out spurious signals from illiquid sessions.

