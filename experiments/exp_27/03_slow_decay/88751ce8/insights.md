# Factor `88751ce8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e466e03f`; explore=`01d282c5`; inspirations=`e9adc88b`, `16cc6f46`

## Why this mutation
The program suffers from high turnover and extreme persistence. By replacing the stale additive composite with an interaction-based mechanism that incorporates USDRUB volatility and Parkinson-volatility-weighted microstructure gaps, we aim to capture regime-sensitive alpha while reducing the reliance on noisy raw correlations.

## Insights used
- turnover_optimization
- mechanism_shift
- strategy_mutation

## Concrete changes from the parent
1. **Replaced the additive signal composite with a volatility-weighted interaction of overnight gaps and intraday drifts.** — Interaction-based signals reduce the dilution of alpha-predictive power by noise, and volatility weighting (using Parkinson range) focuses the signal on regimes where price discovery is most efficient.
2. **Integrated USDRUB volatility as a macro-regime filter to modulate signal intensity.** — Exogenous macro-tilts help differentiate between idiosyncratic stock performance and market-wide liquidity shocks, reducing the style correlation with pure momentum clones.
3. **Removed long-term EMA/DECAYLINEAR smoothing in favor of a shorter-term microstructure-focused approach.** — The IC decay horizon was only 1 bar; excessive smoothing was masking the signal's true alpha, leading to high autocorrelation and excessive turnover costs.

