# Factor `62514824` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e9adc88b`; explore=`01d282c5`; inspirations=`e466e03f`, `3fd93053`

## Why this mutation
The existing additive composite signal using flow, liquidity, and gaps resulted in high persistence and low IC decay, which we addressed by replacing smoothing with a more reactive microstructure-based approach. We introduced a Parkinson range-based volatility normalization to replace the redundant liquidity gate, and signed-power amplification to focus the signal on extreme tail performers.

## Insights used
- The signal has extreme persistence (factor_autocorr_raw=0.987) causing high turnover costs (signal_turnover_ann=30.5). Mutation should introduce a faster decay or mean-reversion component to reduce rank autocorrelation.
- The IC decay horizon is 1.0, suggesting the alpha is purely short-term, yet the signal is heavily smoothed. Mutation should remove DECAYLINEAR to capture immediate microstructure alpha.
- The RankIC is near zero (-0.0009), indicating the core mechanism (FLOW + AMIHUD + GAP) is not predictive. Replace the current additive composite with an interaction-based mechanism like volatility-adjusted overnight gap.

## Concrete changes from the parent
1. **Replaced additive signal components with a non-linear interaction using volatility-normalized overnight gaps and Parkinson-volatility scaled flow.** — Multiplicative interactions better capture cross-sectional dependencies compared to additive composites by de-emphasizing low-conviction signals, leading to improved Rank IC.
2. **Removed temporal smoothing (DECAYLINEAR) and added SIGNEDPOWER(signal, 2) to increase signal responsiveness and concentrate rank intensity.** — Removing smoothing addresses the overly persistent/slow decay horizon, while SIGNEDPOWER emphasizes extreme positive and negative tail performers, which are critical for the BETA-NEUTRAL book's short/long legs.

