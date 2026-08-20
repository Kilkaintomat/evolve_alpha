# Factor `336081a3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8e5c9d38`; explore=`4375fe88`; inspirations=`59f63c06`, `baec2f44`

## Why this mutation
This factor synthesizes price-volume microstructure (VWAP deviation) with liquidity-adjusted volume signals to improve signal-to-noise ratio. By introducing a decay-linear smoothing and cross-sectional normalization, we address the high-turnover fragility of the parent strategy while maintaining its innovative mechanism.

## Insights used
- Factor turnover is high (92.7). Incorporate a rank-based smoothing or an EMA on the final factor output to stabilize positions and lower transaction costs, targeting autocorr > 0.9.
- Incorporate price-volume divergence by comparing the closing price to the VWAP directly. Ratioing (close / vwap) - 1 can act as a pressure proxy, potentially outperforming pure correlation.

## Concrete changes from the parent
1. **Implemented a continuous VWAP-deviation pressure proxy combined with liquidity normalization.** — Replacing binary correlation thresholds with continuous price-volume divergence (Close/VWAP - 1) captures intraday microstructure accumulation better, while normalized turnover guards against liquidity-related noise.
2. **Added time-series decay-linear smoothing to the final factor output.** — Aggressive smoothing targets the requirement for high rank-autocorrelation to minimize the turnover regularizer and stabilize the long-only book entry/exit.

