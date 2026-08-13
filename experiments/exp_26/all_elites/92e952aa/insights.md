# Factor `92e952aa` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`630512e3`; explore=`4f08f7e3`; inspirations=`41c23d0e`, `a1ae36e8`

## Why this mutation
The current factor suffers from high turnover and poor signal recency. I am introducing a liquidity-adjusted VWAP-to-close deviation and a shorter-term correlation window to improve responsiveness, while incorporating a volatility-gate to dampen noise during unstable regimes.

## Insights used
- [strategy_mutation] (beneficial) (high): Current signal turnover (12.5) exceeds the target threshold (~10). High autocorr (0.997) suggests over-smoothing.
- [mechanism_design] (beneficial) (medium): The intraday pressure component uses raw VWAP. Replace with VWAP-to-close deviation ((c - vwap) / c) to capture institutional execution slippage anomalies.
- [strategy_mutation] (fragile) (high): RankICIR_recency is negative (-0.210), indicating recent performance decay. This suggests the 60-day lookback is misaligned with current regime dynamics.

## Concrete changes from the parent
1. **Reduced smoothing window and adjusted microstructure anomaly metric; changed DECAYLINEAR from 60 to 30 and used (c - vwap) / (c + 1e-9) as the pressure metric.** — Reducing the smoothing window increases signal responsiveness, helping resolve the negative recency-weighted RankICIR, while switching to a relative VWAP-to-close deviation better captures institutional execution slippage.
2. **Added a market-volatility gate using rolling SD of IMOEX returns to dampen signals during periods of high market uncertainty.** — Integrating a volatility-based gate prevents the strategy from over-trading during unstable market regimes, which helps in improving the Martin Recency score and overall Sharpe ratio.

