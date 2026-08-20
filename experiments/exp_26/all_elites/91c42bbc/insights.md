# Factor `91c42bbc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`eb086e5c`; explore=`020fd739`; inspirations=`dac6a8b9`, `6a7b2efe`

## Why this mutation
The prior factor suffered from high turnover and noise due to aggressive decay and multiplicative signal blending. This revision shifts to an additive, multi-factor framework incorporating overnight gap behavior, price-volume conviction, and liquidity-normalization to improve signal stability and reduce style-correlation.

## Insights used
- The signal decay (15 bars) is too aggressive, resulting in an ic_decay_horizon_raw of 1.0. Increase the decay window or use an EMA to lengthen the information horizon.
- The current signal is neutralized by ZSCORE(RANK(x)). Remove ZSCORE(RANK(x)) to preserve the raw alpha magnitude, as the beta-neutral projection performs its own normalization.
- Factor_autocorr_raw is 0.9, leading to high signal turnover (65.5). Introduce an explicit rank-based smoothing or target a lower turnover to decrease cost.

## Concrete changes from the parent
1. **Shifted from multiplicative signal blending to additive component summation.** — Multiplicative interactions amplify noise and tail-sensitivity; additive composition provides a more robust cross-sectional distribution and reduces sensitivity to outlier spikes.
2. **Increased decay window from 15 bars to 60 days using EMA.** — The 15-bar window was overly reactive, contributing to excessive turnover and low information horizon (1.0). Moving to a 60-day EMA improves signal persistence.
3. **Introduced intraday volume-weighted price-return conviction.** — Integrating volume-price correlation captures conviction-driven trends, diversifying the alpha beyond simple gap-filling strategies.

