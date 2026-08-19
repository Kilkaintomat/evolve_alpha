# Factor `a12a6257` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`48bc6f91`; explore=`ebbd9cde`; inspirations=`62137944`, `a95cdd40`

## Why this mutation
I am introducing a non-linear volume filter and an intraday price range condition to refine the overnight gap reversal, addressing the identified issues of excessive turnover and low RankIC. By combining these microstructure signals with a longer decay, I expect to improve signal persistence and reduce the turnover penalty while maintaining the core predictive edge of the gap mechanism.

## Insights used
- The factor has high turnover (273.5) and autocorrelation (0.949), causing large turnover penalties. Shift toward slower, more persistent signals by increasing the EMA window from 30 to 100+ bars.
- Introduce a non-linear volume filter (e.g., exponential or step-function) to ignore low-conviction noise while capturing high-conviction liquidity-driven reversals.
- Incorporate intraday price-range metrics (e.g., Parkinson volatility or High-Low range) as a conditioning variable to normalize the gap signal by local intraday volatility.

## Concrete changes from the parent
1. **Replaced linear volume dampening with a non-linear exponential volume filter and introduced a Parkinson volatility normalization.** — Linear volume dampening often fails to distinguish between 'noisy' high volume and 'informative' high volume; an exponential dampener suppresses noise more aggressively. Parkinson volatility normalizes the gap signal by the daily price range, ensuring the signal strength is relative to the stock's current intraday volatility environment.
2. **Increased signal smoothing horizon using DECAYLINEAR to 150 bars.** — Expanding the decay window improves signal persistence (reducing churn) and directly addresses the high turnover penalty observed in parent metrics.

