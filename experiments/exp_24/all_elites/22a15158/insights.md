# Factor `22a15158` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1ba3e7c6`; explore=`376be22a`; inspirations=`d6a9c5f3`, `0599a098`

## Why this mutation
Increased liquidity sensitivity by incorporating turnover-weighted directional counts and refined the regime filter's sensitivity to market regime changes. Improved signal responsiveness by reducing smoothing windows while maintaining integrity through beta-neutralization.

## Insights used
- The DECAYLINEAR(140) smoothing is too heavy, leading to high Lag-1 autocorrelation (0.997). This limits the ability to capture rapid regime changes. Reduce the window to 60-90.
- Current signal relies on price-based metrics. Integrate volume-based turnover ratios (turnover column) to identify liquidity-driven anomalies, which are distinct from price-only momentum signals.
- The tanh-based market regime filter (mkt_ema_fast - mkt_ema_slow) is overly aggressive, causing large swings in signal exposure. Reduce the scaling factor (15) to allow smoother transitions.

## Concrete changes from the parent
1. **Reduced signal smoothing window from 140 to 90 days to increase signal responsiveness and reduce rank autocorrelation.** — High autocorrelation (0.997) suggests the factor may be too stagnant. A shorter window allows the factor to catch short-term regime changes while still benefiting from DECAYLINEAR's noise reduction.
2. **Softened the market regime filter by reducing the tanh scaling factor from 15 to 8.** — Aggressive scaling leads to binary signal behavior. A lower multiplier allows for a more nuanced 'fade' in and out of the market based on trend divergence.
3. **Integrated a liquidity-weighted directional signal by combining relative changes with turnover.** — Combining turnover with directional counts identifies high-conviction moves versus noise, helping isolate idiosyncratic performance from purely volume-driven volatility.

