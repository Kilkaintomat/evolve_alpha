# Factor `81d3295f` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`3b15289a`; explore=`7d20f279`; inspirations=`328fe90e`, `165362ee`

## Why this mutation
The current factor suffers from high turnover relative to its information horizon, failing to capture residual alpha efficiently. By replacing the noisy Parkinson-based volatility normalizer with a structural liquidity-based rank and introducing a regime-aware beta-residual interaction, I aim to stabilize the cross-sectional ranking while better aligning with the T+2 beta-residual target.

## Insights used
- Signal turnover is excessive (353.0) relative to autocorrelation (0.945), suggesting the DECAYLINEAR(45) window is insufficient.
- The 60-bar REGBETA window for residual returns is too long, masking intraday volatility dynamics.
- ZSCORE on a signal dominated by noisy Parkinson volatility (vol_proxy) leads to unstable tails. Use RANK instead of ZSCORE to bound outliers and improve cross-sectional robustness against extreme price movements.

## Concrete changes from the parent
1. **Replaced Parkinson-volatility-based ZSCORE normalization with a rank-based ordinal transformation.** — ZSCORE is sensitive to the extreme outliers often found in microstructure signals; RANK provides a bounded, robust cross-sectional ordering that directly aligns with the rank-correlation objective.
2. **Reduced the beta-residualization window from 60 to 20 bars and increased the signal smoothing window from 45 to 90.** — A faster beta estimation captures regime-relevant sensitivity, while a longer smoothing window dampens transient noise, improving the RankICIR by reducing unnecessary signal churn.

