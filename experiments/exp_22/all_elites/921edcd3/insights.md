# Factor `921edcd3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`05d678b1`; explore=`7dfe21b1`; inspirations=`573d82a3`, `6736f803`

## Why this mutation
This mutation focuses on improving the information horizon and signal responsiveness by replacing the static EMA(10) with a more dynamic, shorter-window decay linear smoother and incorporating a lead-lag cross-sectional feature as suggested by the insights. By integrating a lead-lag component with the IMOEX market move and shortening the liquidity shock window, we expect better alignment with beta-residual forward returns and reduced turnover.

## Insights used
- The EMA(10) smoothing on the raw_signal is causing excessive rank persistence (autocorr 0.95) and high turnover; reduce the EMA window to 5 or use a decay_linear to improve responsiveness.
- The Amihud shock is currently based on 63-day means; shifting to a shorter 21-day window may better capture contemporary liquidity-driven microstructure anomalies and improve the RankIC decay horizon.
- To avoid clone rejection, incorporate a cross-sectional lead-lag mechanism by regressing returns against lagged IMOEX market moves.

## Concrete changes from the parent
1. **Replaced EMA(10) smoothing with a 5-day DECAYLINEAR smoothing to enhance signal responsiveness.** — High autocorrelation (0.95+) indicated excessive persistence; shifting to a DecayLinear(5) increases responsiveness to recent regime shifts while keeping turnover in check.
2. **Shifted Amihud liquidity shock anomaly from a 63-day to a 21-day rolling window.** — Microstructure anomalies are transient. A shorter lookback captures more contemporary liquidity patterns, improving the signal's decay horizon.
3. **Added a cross-sectional lead-lag component using the correlation between stock returns and lagged IMOEX returns.** — Captures sensitivity to market-wide information flow, providing a mechanism that is conceptually distinct from simple momentum.

