# Factor `9889db9e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`94320a40`; explore=`28430cd5`; inspirations=`1d4a2b6c`, `6b30cbf5`

## Why this mutation
I am addressing the identified latency in the signal by reducing the window lengths for conviction and microstructure components to align with the observed 1.5-bar decay horizon. Simultaneously, I am introducing a relative price-to-high path-quality filter to mitigate the 'liquidity trap' risk, improving tail-risk management and consistency.

## Insights used
- High factor_autocorr_raw (0.984) and low ic_decay_horizon_raw (1.5) indicate the current signal is too slow/laggy to capture intraday alpha, leading to high turnover regularization costs (32.0 signal_turnover_ann).
- Reduce window lengths (e.g., to 5-10 days) to match the information decay of 1.5 bars.
- Introduce a path-quality factor such as the ratio of current price to the 20-day high to penalize stocks in persistent downtrends, which currently may be shorted as 'liquidity traps'.

## Concrete changes from the parent
1. **Shortened lookback windows for microstructure conviction and smoothing.** — Reducing windows from 15-20 days down to 5-10 days aligns the signal frequency with the rapid 1.5-bar information decay, reducing lag and lowering unnecessary turnover penalties.
2. **Integrated a path-quality filter based on current price relative to the 20-day high.** — This filter penalizes securities in persistent downtrends, preventing the long-only strategy from being trapped in long-term losers that exhibit high liquidity-spread anomalies, thereby improving Martin Recency and reducing drawdown.

