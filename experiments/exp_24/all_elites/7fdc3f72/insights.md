# Factor `7fdc3f72` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`6c99b1f0`; explore=`8899a0df`; inspirations=`ee1e5806`, `6ec6ba8e`

## Why this mutation
I am introducing a cross-sectional lead-lag mechanism and replacing the rigid 504-day decay with a more responsive 90-day window to reduce turnover and improve signal decay. A non-linear power-based drawdown dampener is introduced to replace the overly punitive linear clip, aiming to stabilize the Martin metric while preserving exposure to healthy vol.

## Insights used
- The DECAYLINEAR(raw_signal, 504) smoothing creates excessive turnover (46.8). Reduce the window to 60-120 days to capture faster regime changes and improve RankIC decay, raising the RankICIR.
- Add a cross-sectional lead-lag mechanism using the correlation between the stock's return and the lagged IMOEX return (REGBETA(ret, mkt_ret.shift(1), 60)). This provides a new, non-canonical signal source.
- Drawdown dampener (final_signal * (1 + drawdown.clip(-0.5, 0))) is dragging down Martin metric. Replace with a non-linear scaling (e.g., log or power) to avoid punishing stocks for minor, healthy volatility.

## Concrete changes from the parent
1. **Reduced signal smoothing window from 504 days to 90 days to decrease turnover and increase information capture speed.** — High autocorrelation and excessive turnover in the parent program indicated that the 504-day decay was too rigid for dynamic regimes; 90 days provides better reactivity.
2. **Integrated a cross-sectional lead-lag factor based on the 60-day rolling beta of the stock's return to the lagged market return.** — Incorporating systematic lead-lag dynamics adds a non-canonical alpha source that exploits microstructural delays in pricing index exposure.
3. **Replaced the linear drawdown clip with a power-based dampener (1.0 + drawdown^2 * sign(drawdown)).** — Linear caps are often too sharp; squaring the drawdown provides a softer, convex penalty that preserves capital for stocks with minor, transient volatility while keeping the filter robust.

