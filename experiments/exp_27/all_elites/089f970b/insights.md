# Factor `089f970b` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`bfab8f49`; explore=`edc31411`; inspirations=`413b2e9d`, `fa895de6`

## Why this mutation
The current factor suffers from high turnover and low information content due to excessive EMA smoothing and noisy inputs. I am introducing a microstructure-sensitive, regime-adaptive mechanism that uses dynamic ZSCORE normalization and a relative-strength gap interaction to capture liquidity-driven reversals while suppressing spurious noise.

## Insights used
- The signal decay is too fast (ic_decay_horizon_raw=3.2) while the smoothing is too heavy (EMA=90). The combination leads to low rank_ic (0.001). Reduce smoothing to allow more signal responsiveness.
- Parkinson volatility scaling (vol_regime) is static. Shift to a dynamic normalization (e.g., ZSCORE of Parkinson vol) to better suppress noise during high-volatility regimes.
- The factor relies on raw gap which is noise-prone. Replace linear gap with a magnitude-adjusted measure (e.g., signed gap scaled by recent range) to improve the signal-to-noise ratio.

## Concrete changes from the parent
1. **Replaced static volatility scaling with a dynamic ZSCORE normalization of Parkinson volatility, ensuring regime-appropriate signal suppression.** — Static scaling fails during structural breaks; ZSCORE normalization creates a stationary signal distribution, improving cross-sectional robustness.
2. **Introduced a magnitude-adjusted overnight gap measure scaled by rolling price range, replacing the raw linear gap.** — Raw gaps are often driven by noise; scaling by range normalizes the sentiment signal against recent realized price action, improving the signal-to-noise ratio.
3. **Reduced the final smoothing horizon and moved to a hybrid persistence measure to balance signal responsiveness with turnover constraints.** — Excessive 90-bar EMA induced too much lag; a 45-day EMA combined with improved signal content allows for faster alpha capture without sacrificing stationarity.

