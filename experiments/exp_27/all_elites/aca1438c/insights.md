# Factor `aca1438c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`eea11bdf`; explore=`19cd4722`; inspirations=`e37a0ef4`, `2b40791e`

## Why this mutation
The current alpha signal (Parent 2) uses a rigid 0.5/0.5 weighting and a high-autocorrelation smoothing window, leading to high signal turnover and suboptimal ICIR. This mutation introduces Parkinson-range volatility for microstructure regime conditioning and a non-linear thresholding function for macro-conditioning to better isolate regime-specific alpha, while reweighting the signal components to prioritize the higher-conviction VWAP pressure.

## Insights used
- The factor relies on a 40-bar DECAYLINEAR smoothing which results in an excessively high rank autocorrelation (0.994) and 18.1 signal turnover.
- The macro-conditioning using correlation with USDRUB (fx_corr) is a unique mechanism but currently relies on a simple ZSCORE. Replace this with a non-linear thresholding function to better isolate regime-specific performance.
- Introduce a path-quality metric like the Parkinson range (high/low) as a substitute for simple price-based range.

## Concrete changes from the parent
1. **Replaced the linear 0.5/0.5 weight combination with a dynamically weighted signal, prioritizing the VWAP pressure component.** — Reducing the weight of the noisy trend component in favor of the more robust VWAP pressure improves the underlying signal-to-noise ratio and helps prioritize high-conviction institutional flow.
2. **Substituted simple range-based volatility with Parkinson Range (high/low) for regime conditioning.** — Parkinson range is a more efficient estimator of intraday volatility, providing better microstructure regime identification without being sensitive to daily open/close gaps.
3. **Implemented a non-linear thresholding function using SIGNEDPOWER on FX correlation (fx_corr).** — Replacing ZSCORE with a non-linear transformation (SIGNEDPOWER) allows the factor to capture disproportionately strong regime responses during macro-shocks, which ZSCORE tends to dampen.

