# Factor `1847dcba` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d52e56be`; explore=`31a21ff8`; inspirations=`acd4a731`, `b56eb511`

## Why this mutation
The current signal relies on a static volume-drift, which is prone to turnover and regime-blindness. I am introducing a dynamic component: a VWAP-minus-Close spread as a measure of hidden execution pressure, and replacing the raw Amihud divisor with a rank-based transform to mitigate the sensitivity to microstructure outliers. This hybrid approach aims to capture institutional flow while stabilizing the signal distribution for better beta-neutral book projection.

## Insights used
- mechanism_design: beneficial: high: The factor fails to exploit intraday microstructure. Introduce a 'VWAP-minus-Close' spread signal to capture hidden institutional execution pressure as an alternative to the current volume-drift mechanism.
- mechanism_design: harmful: high: The signal uses a liquidity-weighted drift (rank_ic=0.01) but the extremely high factor_autocorr_raw (0.998) indicates excessive persistence, causing the model to miss regime shifts. Introduce time-varying volatility scaling to improve responsiveness.
- strategy_mutation: fragile: medium: Amihud liquidity as a divisor (amihud+1e-9) creates extreme sensitivities during high-volatility regimes. Replace the raw Amihud divisor with a rank-based transform or log-transform to stabilize the cross-sectional distribution.

## Concrete changes from the parent
1. **Introduced intraday VWAP-to-Close spread as a microstructure indicator of price pressure.** — VWAP vs Close spreads capture hidden execution pressure; this provides a new, independent signal component beyond pure volume-weighted returns, reducing correlation with existing momentum-style factors.
2. **Replaced raw Amihud divisor with a RANK-based liquidity normalization.** — Raw liquidity metrics create extreme outliers in the cross-section; ranking the liquidity metric ensures a stable distribution of weights across all assets, preventing a few illiquid names from skewing the total signal.
3. **Shortened the DECAYLINEAR smoothing window from 90 to 45 bars.** — The previous 90-bar window was overly rigid, causing the high autocorrelation that led to missed regime shifts; 45 bars provides a better balance between signal persistence and timeliness.

