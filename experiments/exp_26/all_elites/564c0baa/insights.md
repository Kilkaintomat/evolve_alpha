# Factor `564c0baa` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`db959d79`; explore=`d791ae88`; inspirations=`694d2b7c`, `e92da20f`

## Why this mutation
The factor currently suffers from high turnover and persistence near the saturation limit. By introducing a non-linear interaction between VWAP pressure and Amihud illiquidity, and incorporating Parkinson volatility into a multiplicative dampener, we decouple the signal from simple momentum while enhancing microstructure-responsiveness.

## Insights used
- The current signal blends microstructure pressure and overnight gaps. The high factor_autocorr_raw (0.898) suggests high persistence, but signal_turnover_ann (51.7) is high. Consider reducing the DECAYLINEAR window from 25 to 15 to capture faster microstructure moves.
- Current liquidity conditioning (liq_norm) uses a log-transformed turnover ratio. Consider introducing an Amihud illiquidity measure (abs(ret)/value) as a conditioning term to better filter out noisy, low-liquidity trades that contribute to MDD.
- The signal synthesis uses simple addition. The autocorrelation (0.898) is near the saturation threshold of 0.9. The mutation agent should explore non-linear interactions (e.g., SIGNEDPOWER) to reduce persistence without losing information quality.

## Concrete changes from the parent
1. **Replaced simple additive signal combination with a multiplicative interaction term, scaling VWAP pressure by an Amihud illiquidity proxy.** — Simple arithmetic synthesis often leads to high style correlation and excessive persistence. Scaling microstructure pressure by an Amihud-based liquidity filter forces the signal to prioritize high-conviction, liquid regimes, reducing noise and improving turnover efficiency.
2. **Reduced DECAYLINEAR smoothing window from 25 to 15 bars.** — Decreasing the window improves signal responsiveness to intraday microstructure shocks, which directly addresses the high lag identified in current autocorrelation metrics.
3. **Integrated Parkinson volatility as a multiplicative dampener instead of a simple additive penalty.** — By multiplying by the inverse of Parkinson volatility, the signal is dynamically dampened in volatile regimes, providing a robust tail-risk filter that improves sortino and Sharpe ratios.

