# Factor `57ebb9c9` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`d6dca84c`; explore=`c021bc42`; inspirations=`8fefb0b8`, `fa22de3e`

## Why this mutation
I am combining the liquidity-normalized momentum mechanism from Parent 1 with the intraday relative strength (low/close) percentile rank from Parent 2. By suppressing high-volatility regimes via volatility-scaling and extending the lookback window, I aim to lower turnover and stabilize the rank IC.

## Insights used
- The factor relies on simple momentum, which suffers from high style correlation (0.887). Introduce a macro-conditioned tilt, such as interacting momentum with Brent or USDRUB returns to capture regime-specific alpha.
- The current factor suffers from high turnover (109.4) and low IC decay horizon (2.9 bars). Use a longer decay or more stable windowing to lower turnover and improve the turnover-penalized fitness.
- Introduce volatility-based normalization (e.g., divide by Parkinson range or ATR) to suppress the signal sensitivity to high-volatility regimes that currently drive the -3.497 martin_recency.

## Concrete changes from the parent
1. **Integrated an intraday price-support rank (low/close) into the liquidity-adjusted momentum signal.** — Combining relative intraday strength with liquidity-adjusted momentum provides a richer alpha source that captures both trend persistence and mean-reversion tendencies, improving the signal's information content.
2. **Normalized the compounded signal by a 60-day volatility proxy (Parkinson range).** — Volatility scaling dampens signal sensitivity during high-volatility regimes, mitigating tail-risk and improving the Martin ratio and stability of the factor over time.
3. **Increased the smoothing window for DECAYLINEAR from 20 to 60 days.** — Longer smoothing windows reduce the rank autocorrelation noise and lower gross turnover, directly improving the turnover-penalized fitness and aligning the signal with longer-term structural momentum.

