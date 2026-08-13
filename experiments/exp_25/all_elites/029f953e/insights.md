# Factor `029f953e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fbc06123`; explore=`f03adbcc`; inspirations=`2f52a0ce`, `e2d4d08a`

## Why this mutation
I am introducing a signed volume-return correlation to improve signal conviction and diversifying the source model by adding an overnight gap component as per the beneficial strategy_mutation insights. By keeping the Parkinson-volatility normalizer and the abnormal volume gate, I refine the existing structure to improve RankICIR and reduce reliance on slow, potentially lagging EMA smoothing.

## Insights used
- The signal uses (Close-VWAP)/Close, which captures intraday mean-reversion. Incorporate overnight gaps (Close_t-1 to Open_t) to add a distinct mechanism outside pure intraday liquidity pressure.
- The Parkinson volatility normalizer is effective. Introduce a signed term, such as the correlation between returns and volume, to differentiate between bullish vs bearish liquidity-driven pressure.
- High factor_autocorr_raw (0.974) and low signal_turnover_ann suggest the signal is very slow. The EMA(60) smoothing is aggressive, potentially lagging behind microstructure changes. Reduce smoothing to improve RankIC/RankICIR.

## Concrete changes from the parent
1. **Integrated an overnight Return gap component to the signal formulation.** — Adding (Open/Prev_Close - 1) captures information diffusion that happens outside of intraday trading hours, diversifying the alpha mechanism beyond pure liquidity-driven mean reversion.
2. **Replaced simple volume conviction with a signed volume-return correlation term.** — Integrating the correlation between daily returns and volume provides a directional bias (bullish vs bearish liquidity pressure), improving the distinction between mean-reverting and trending liquidity shocks.
3. **Reduced the smoothing EMA lookback from 60 to 30.** — Lowering the smoothing window addresses the sluggish response to microstructure changes identified in the high autocorrelation metrics, allowing the signal to adapt faster to new regimes while keeping turnover within reasonable bounds.

