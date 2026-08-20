# Factor `192cbbe4` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`154f88b9`; explore=`97a6a017`; inspirations=`9dd4cdee`, `7fa1676c`

## Why this mutation
The current factor suffers from extreme turnover (114.1) and negative PnL due to reactive, multi-factor complexity. This revision simplifies the mechanism into a robust VWAP-divergence signal smoothed by a 60-day decay, replacing unstable macro-conditioning and short-term range volatility with structural VWAP-based order flow metrics.

## Insights used
- High turnover (114.1) significantly penalizes fitness. The current signal is too reactive; introduce stronger smoothing or decay mechanisms to decrease signal_turnover_ann and stabilize RankICIR.
- The 'price_action' microstructure measure uses volume on the denominator but excludes VWAP. Explore a VWAP-divergence mechanism (close/vwap - 1) which is a more robust indicator of institutional order flow.
- The factor relies on raw prices in 'price_action'. Normalize price inputs by their trailing range (High-Low) before combining with volume to ensure the signal is scale-invariant across different priced stocks.

## Concrete changes from the parent
1. **Implemented a VWAP-divergence mechanism (close / vwap - 1) as the primary alpha generator, replacing the high-turnover price/volume interaction.** — VWAP-based metrics provide a more stable, institutional-focused measure of order flow imbalance, which is less prone to the noise and high turnover associated with raw high-low range measures.
2. **Normalized price deviation inputs using a trailing 60-day range (High-Low) and applied a 60-day DECAYLINEAR smoothing.** — Normalization ensures scale-invariance across different priced stocks, while the longer decay window significantly reduces signal churn and turnover costs, directly addressing the fitness penalty.

