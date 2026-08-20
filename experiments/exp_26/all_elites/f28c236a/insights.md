# Factor `f28c236a` — how the LLM arrived at it

**Mutation archetype:** Approach Synthesis

**Parents:** exploit=`5631406f`; explore=`aeb8a2c9`; inspirations=`ab78e288`, `83d9febe`

## Why this mutation
This model synthesizes the high-conviction volume-flow mechanism of Parent 2 with the robust volatility-dampened trend-following architecture of Parent 1. By replacing the short-term volume RSI with a longer-windowed, beta-residualized price-volume interaction and applying aggressive EMA smoothing, we significantly reduce turnover and improve signal stability.

## Insights used
- The factor has high turnover (122.5) and low rank autocorrelation (0.753), dragging fitness. Transition from fast intraday/overnight signals to more persistent structural trends to improve signal stability.
- Current signal turnover is excessive (219.6 annual). High turnover regularizer (0.549) penalizes fitness significantly. Increase the window size (currently 10) to improve signal persistence and reduce turnover cost.
- Factor autocorrelation (0.408) is low, causing high churn. Implement EMA smoothing on the final output to slow down ranking updates and align with the desired rank autocorrelation >= 0.9.

## Concrete changes from the parent
1. **Replaced short-term 10-bar volume RSI with a 60-bar beta-residualized price-volume correlation mechanism.** — Short-term volume signals are too noisy; moving to a 60-bar window aligns with the liquidity filter, reducing signal turnover and enhancing the information horizon.
2. **Introduced heavy EMA smoothing (window=40) on the resulting factor rank.** — Low rank autocorrelation was penalized heavily by the turnover regulator; EMA smoothing enforces signal persistence, directly improving the fitness by lowering turnover costs.
3. **Integrated volatility-adjusted beta-neutral residualization.** — Residualizing against the market (IMOEX) ensures the factor captures idiosyncratic alpha, which has historically shown higher stability than price-only signals.

