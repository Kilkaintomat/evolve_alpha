# Factor `3101c679` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`9bcd927d`; explore=`358039ab`; inspirations=`19fc8e7b`, `1663a350`

## Why this mutation
The current signal is too slow (90-day decay) and overly reliant on a binary macro trend, causing high rank autocorrelation and poor coverage. I am introducing a liquidity-aware flow signal by interacting Amihud shock detection with the overnight-intraday gap to differentiate from pure trend-following, while reducing the decay window to improve responsiveness.

## Insights used
- turnover_optimization
- strategy_mutation
- signal_mechanics

## Concrete changes from the parent
1. **Replaced the binary 90-day USDRUB trend with an Amihud-based liquidity shock metric to weight price contributions.** — Binary macro conditioning is too rigid; Amihud-weighted flows effectively capture institutional conviction and reduce noise, leading to better regime adaptation and smoother performance.
2. **Introduced an overnight-intraday gap component into the flow signal.** — Adding gap information provides uncorrelated short-term alpha that helps break the high rank autocorrelation (0.98) found in the current slow-moving trend signal.
3. **Reduced the DECAYLINEAR smoothing window from 90 to 45 bars.** — A 90-bar window is too slow for MOEX microstructure. Shortening it increases turnover slightly but significantly improves signal responsiveness and ICIR, moving away from a high-autocorrelation plateau.

