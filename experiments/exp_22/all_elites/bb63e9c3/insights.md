# Factor `bb63e9c3` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`407b1085`; explore=`ff8096b7`; inspirations=`1870ab1e`, `a007cd90`

## Why this mutation
I am combining the structural robustness of long-term trend momentum (Parent 1) with the microstructure-aware friction modeling (Parent 2). By introducing a regime-dependent USDRUB trend sign and increasing smoothing windows, I aim to stabilize the signal against high-frequency turnover while maintaining sensitivity to macro-structural shifts.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_design][beneficial][high]
- [parameter_tuning][beneficial][medium]

## Concrete changes from the parent
1. **Implemented a macro-based regime-conditioning mechanism using a 60-day USDRUB trend sign.** — Conditioning the trend component on the sign of the FX trend captures regime-dependent persistence in momentum, mitigating the overfitting previously observed in pure residual trend signals.
2. **Increased EWMA smoothing windows to 500 days for trend and liquidity components.** — Expanding the lookback horizon stabilizes rank autocorrelation, effectively lowering signal turnover costs and reducing susceptibility to transient, noisy market shocks.
3. **Replaced the volatile Parkinson volatility term with a rank-normalized volatility Z-score.** — Standardizing the volatility penalty cross-sectionally prevents extreme outlier values from dominating the signal, ensuring that volatility-based damping is more balanced across the universe.

