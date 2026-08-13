# Factor `d815960c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9541a28e`; explore=`93678210`; inspirations=`1535268c`, `99de8c3f`

## Why this mutation
I synthesized microstructure-based alpha by combining overnight gap sentiment with intraday VWAP-relative momentum, effectively replacing the high-churn trend-following heuristic. By introducing a liquidity-conditioned volatility gate and using longer-horizon DECAYLINEAR smoothing, I address the high-turnover penalty while maintaining responsiveness to microstructure pressure.

## Insights used
- The current factor mimics momentum by using a 12-bar moving average of (H+L+C)/3. Excessive churn (100.4 annual turnover) and style correlation (0.768) suggest this is a style clone. Mutate by incorporating liquidity-adjusted price-volume signals.
- The 12-bar window for the mean reversion mechanism is likely too short, causing high turnover (0.847 autocorr) and negative martin_recency (-3.399). Increase the window or introduce decay to stabilize signal persistence.
- The current factor lacks microstructure awareness. Incorporate turnover ratio or Amihud illiquidity measures (e.g., abs(ret)/value) to condition the mean reversion, reducing signal noise and improving beta-residual performance.

## Concrete changes from the parent
1. **Integrated an overnight gap sentiment signal scaled by relative volume.** — Overnight price gaps capture information diffusion that is independent of daily trends; scaling by relative volume filters out low-conviction noise, providing a mechanism that diversifies away from pure trend-following.
2. **Implemented a liquidity-aware volatility gate using normalized turnover and range-based volatility.** — Conditioning the signal on local liquidity (as measured by turnover) and intraday volatility (Parkinson range) reduces exposure to illiquid, high-noise assets, which is essential to dampen turnover and improve beta-residual performance.
3. **Extended signal smoothing horizon to 120 days using DECAYLINEAR.** — Increasing the smoothing window significantly reduces rank churn and signal noise, directly mitigating the 0.251 turnover regularizer penalty observed in the parent strategy.

