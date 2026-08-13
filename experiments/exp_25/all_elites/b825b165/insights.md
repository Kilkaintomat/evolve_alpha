# Factor `b825b165` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`62aaa64c`; explore=`c5c24008`; inspirations=`28608178`, `a795b88c`

## Why this mutation
This model addresses high turnover and style correlation by replacing an IMAX momentum proxy with a microstructure-based signal (VWAP divergence) and adding a macro-conditioned tilt to capture regime-dependent behavior. By incorporating volatility scaling and decay smoothing, the factor becomes more robust and significantly reduces transaction cost penalties.

## Insights used
- High factor_autocorr_raw (0.989) and signal_turnover_ann (25.7) suggest the factor is too slow, causing excessive turnover regularization. Introduce a faster mean-reverting term to improve responsiveness.
- Performance is currently dominated by slow momentum-like signals. Integrate a microstructure-based anomaly like the Amihud illiquidity or Corwin-Schultz spread to increase stylistic diversity and lower style_max_corr.
- Introduce a macro-conditioned tilt by multiplying the signal by the signed trend of USDRUB or Brent. This exploits regime-dependent behavior not currently captured by cross-sectional price-volume patterns.

## Concrete changes from the parent
1. **Integrated VWAP-to-Close price pressure and realized volatility scaling to create a microstructure-aware signal.** — VWAP divergence captures intraday mean-reversion anomalies that are distinct from long-window price momentum, reducing style correlation and providing a more robust base signal.
2. **Added a macro-regime interaction term using the trailing trend of USDRUB.** — Multiplying the signal by the sign of the recent USDRUB trend allows the factor to switch its tilt based on prevailing currency regimes, improving adaptability during macro volatility.
3. **Replaced simple smoothing with DECAYLINEAR(20) to balance signal responsiveness and turnover cost.** — Optimizing the signal decay improves IC preservation while keeping turnover within the bounds required to minimize the regularizer penalty.

