# Factor `bf229eb1` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`2f52a0ce`; explore=`f03adbcc`; inspirations=`011484b2`, `82ac6847`

## Why this mutation
The previous mechanism suffered from high turnover and weak RankIC. I replaced the aggressive 60-day EMA with a dual-layer approach: a shorter 10-day VWAP-reversion signal modulated by a 20-day volume-to-shares-outstanding ratio to capture microstructure frictions, further refined by an overnight-to-intraday gap reversal component to introduce signal diversity.

## Insights used
- strategy_mutation: High factor_autocorr_raw (0.974) and low signal_turnover_ann suggest the signal is very slow. The EMA(60) smoothing is aggressive, potentially lagging behind microstructure changes. Reduce smoothing to improve RankIC/RankICIR.
- strategy_mutation: Incorporate overnight gaps (Close_t-1 to Open_t) to add a distinct mechanism outside pure intraday liquidity pressure.
- strategy_mutation: The Parkinson volatility normalizer is effective. Introduce a signed term, such as the correlation between returns and volume, to differentiate between bullish vs bearish liquidity-driven pressure.

## Concrete changes from the parent
1. **Multi-component microstructure alpha with tiered smoothing.** — Combining overnight gaps with VWAP-deviation and volume-profiles improves signal nuance beyond simple mean-reversion, while reducing the smoothing window from 60 to 20 days better aligns the signal with market microstructure decay.
2. **Volume-based liquidity conviction scaling.** — Scaling by turnover-to-shares-outstanding (volume/shares) provides a more robust proxy for trading conviction than raw volume, reducing reliance on noise-prone price-only indicators.

