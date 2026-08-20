# Factor `a372184d` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`3439c8da`; explore=`88afc093`; inspirations=`cf3b6caa`, `63cc1482`

## Why this mutation
The current factor suffers from high turnover and poor signal-to-noise ratio. By replacing the Amihud illiquidity proxy with a relative volume-price discrepancy (abnormal turnover) and incorporating an intraday overnight-gap signal, we can better detect microstructure frictions, especially around the market open.

## Insights used
- The signal turnover is extremely high (841.4), destroying fitness.
- Introduce volume-weighted turnover relative to a moving average (e.g., turnover/TS_MEAN(turnover, 60)) to detect abnormal liquidity events.
- Consider adding an intraday component like the 'open-to-close' return or 'overnight gap' (open/previous close) to differentiate from pure daily-bar data, as liquidity frictions are most pronounced at the market open.

## Concrete changes from the parent
1. **Replaced Amihud with abnormal turnover (volume / rolling mean volume) to detect liquidity shocks.** — Abnormal turnover is a more direct proxy for institutional liquidity supply/demand imbalances than the noisy Amihud (return/value) ratio, which is prone to extreme values during low-liquidity regimes.
2. **Incorporated an overnight gap component (open / previous close) with sign-flipping to capture opening microstructure reversal.** — Liquidity frictions are often most pronounced at the market open due to overnight news integration; mean reversion in this gap provides a low-churn, persistent source of alpha.
3. **Applied a DECAYLINEAR filter instead of EMA for lower-latency signal smoothing.** — DECAYLINEAR provides a more robust decay profile for financial time series, reducing the lag inherent in simple EMA while still suppressing high-frequency noise.

