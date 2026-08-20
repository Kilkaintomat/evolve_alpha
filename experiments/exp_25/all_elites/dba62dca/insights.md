# Factor `dba62dca` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`011484b2`; explore=`f03adbcc`; inspirations=`2f52a0ce`, `71e7c02f`

## Why this mutation
This evolution combines microstructure mean-reversion with an overnight gap mechanism to improve signal Alpha. By diversifying the signal source beyond pure VWAP divergence and utilizing a more responsive EMA, we aim to improve RankIC/RankICIR while maintaining low turnover.

## Insights used
- The signal uses (Close-VWAP)/Close, which captures intraday mean-reversion. Incorporate overnight gaps (Close_t-1 to Open_t) to add a distinct mechanism outside pure intraday liquidity pressure.
- The Parkinson volatility normalizer is effective. Introduce a signed term, such as the correlation between returns and volume, to differentiate between bullish vs bearish liquidity-driven pressure.
- High factor_autocorr_raw (0.974) and low signal_turnover_ann suggest the signal is very slow. The EMA(60) smoothing is aggressive, potentially lagging behind microstructure changes. Reduce smoothing to improve RankIC/RankICIR.

## Concrete changes from the parent
1. **Integration of overnight gap normalized by Parkinson volatility.** — Adding (Open/Shift(Close,1)-1) captures overnight frictions that are independent of intraday VWAP pressure, increasing the signal's information content.
2. **Reduced EMA smoothing horizon from 60 to 45.** — Slightly decreasing the smoothing window allows the factor to catch regime shifts and microstructure trends faster, improving RankIC and decay horizon metrics.
3. **Added signed volume-return correlation interaction.** — Weighting the signal by the sign of the local volume-return correlation helps distinguish between liquidity-driven mean reversion and trend continuation, reducing noise.

