# Factor `7f355a96` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6729f259`; explore=`376be22a`; inspirations=`d6a9c5f3`, `929bf305`

## Why this mutation
The previous mechanism suffered from excessive smoothing and binary regime filtering, leading to high autocorrelation and poor responsiveness. This mutation introduces a more granular turnover-driven liquidity metric and replaces the heavy, rigid smoothing with a more agile decay-linear window, while softening the regime filter to improve responsiveness during regime shifts.

## Insights used
- The tanh-based market regime filter (mkt_ema_fast - mkt_ema_slow) is overly aggressive, causing large swings in signal exposure. Reduce the scaling factor (15) to allow smoother transitions.
- The DECAYLINEAR(140) smoothing is too heavy, leading to high Lag-1 autocorrelation (0.997). This limits the ability to capture rapid regime changes. Reduce the window to 60-90.
- Current signal relies on price-based metrics. Integrate volume-based turnover ratios (turnover column) to identify liquidity-driven anomalies, which are distinct from price-only momentum signals.

## Concrete changes from the parent
1. **Reduced the scaling factor of the tanh market regime filter from 15 to 5.** — High scaling factors in tanh functions cause near-binary signal switching, which introduces unnecessary turnover and instability; a value of 5 allows for a more gradual, adaptive signal modulation.
2. **Shortened the signal smoothing window from DECAYLINEAR(140) to DECAYLINEAR(60).** — Excessive smoothing (140 days) trapped the signal in a rigid state (autocorr ~0.997), preventing the strategy from adapting to changing market conditions; 60 days provides a better balance between noise reduction and agility.
3. **Integrated an abnormal turnover signal calculated as the current turnover divided by its 20-day mean.** — Including liquidity-driven flow signals identifies institutional activity distinct from pure price momentum, providing a diversifying alpha source that was previously underexploited.

