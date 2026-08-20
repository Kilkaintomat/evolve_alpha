# Factor `74ed2cef` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`fcaca789`; explore=`5fc6066c`; inspirations=`def4d358`, `8db5df81`

## Why this mutation
This evolution combines the robust mechanism of residualized VWAP deviation from Parent 2 with a stability-focused design to address high signal turnover. By replacing volatile short-term components with a 60-bar EMA and introducing a directional regime switch, we aim to stabilize the factor's ranking and reduce the churn-related penalty.

## Insights used
- High signal turnover (185.9) incurs a significant penalty (0.465). Use longer decay windows in DECAYLINEAR (e.g., 60-120) to smooth the VWAP deviation and stabilize the factor ranking.
- The FX trend interaction (residual_alpha * fx_trend) is noisy. Replace with a regime-conditioned switch using SIGN(fx_trend) to amplify signal directionality only when FX momentum is strong.
- Factor autocorr (0.444) indicates high frequency volatility. Introduce a 5-day EMA over the final combined signal to reduce churn and align with the 3bp trading cost structure.

## Concrete changes from the parent
1. **Replaced short-term microstructure signals with a longer 60-bar DECAYLINEAR smoothing of VWAP deviations.** — High churn is the primary fitness killer. Smoothing the alpha at the input level using a longer horizon significantly improves signal persistence (autocorrelation) and reduces turnover costs.
2. **Transformed FX regime interaction into a binary sign-based multiplier (SIGN(fx_trend)).** — Multiplicative interactions can amplify noise in low-trend regimes. A binary switch (directional filter) provides a cleaner binary regime alignment that isolates periods of strong macro coherence.
3. **Added a 5-bar EMA on the final cross-sectional rank output.** — Introduced a terminal smoothing step to further dampen noise spikes, ensuring the factor ranks are more stable day-to-day, which is critical for the 3bp trading cost structure.

