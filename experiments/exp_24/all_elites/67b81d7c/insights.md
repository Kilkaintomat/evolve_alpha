# Factor `67b81d7c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`4c9321b0`; explore=`f5bb2227`; inspirations=`36fa4cd4`, `e921859b`

## Why this mutation
I am incorporating an Amihud liquidity filter to dampen signal noise in illiquid names as per the liquidity insight, and replacing the short-horizon 20-bar price-volume correlation window with a 60-bar window to reduce noise and improve signal stability. These changes address the high signal turnover and improve the risk-adjusted return profile by prioritizing liquid, consistent pricing dynamics.

## Insights used
- Introduce an Amihud-liquidity factor.
- The 20-bar window for price_vol_corr (component 3) is too short. Increasing to 60 bars would align it with other structural components.
- Signal turnover (49.4) is excessive, incurring high costs. Reduce decay windows (126, 252) to increase stability.

## Concrete changes from the parent
1. **Integrated an Amihud liquidity penalty component into the signal synthesis, scaling down factors for names with high price impact relative to trading volume.** — High turnover often arises from positions in illiquid stocks where execution is costly; this filter directly penalizes such names, improving net PnL by focusing on stocks with easier execution profiles.
2. **Increased the rolling window for the price-volume divergence correlation from 20 to 60 bars.** — A 20-bar window is highly sensitive to transient volatility spikes; shifting to 60 bars provides a more structural perspective on price-flow synchronization, increasing the signal's persistence.
3. **Adjusted the DECAYLINEAR smoothing windows from (126, 252) to (252, 504).** — Lengthening the smoothing horizon increases the rank autocorrelation of the resulting factor, which lowers the annual gross turnover and reduces the impact of the turnover regularizer on the fitness metric.

