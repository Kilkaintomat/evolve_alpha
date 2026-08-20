# Factor `4ba3a56d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`065880c8`; explore=`bfa5593a`; inspirations=`e7ca59a4`, `f32986a4`

## Why this mutation
I am introducing a trend-consistency filter using RSQUARE_T to prioritize high-quality momentum while replacing the noisy VWAP divergence component with a Corwin-Schultz microstructure spread to diversify alpha sources. These changes address high turnover and style-cloning issues mentioned in the insights, aiming to improve the information ratio and turnover-adjusted fitness.

## Insights used
- The signal has high turnover (111.8) and low autocorrelation (0.749), wasting fitness on transaction costs. Increase the decay of DECAYLINEAR or add a smoothing filter to dampen the turnover.
- Style_max_corr is high (0.726). The current factor relies heavily on residual momentum. Incorporate a microstructure-based signal like Corwin-Schultz spread to gain an independent, non-momentum edge.
- The factor currently uses raw residual returns for momentum. Experiment with replacing simple momentum with a trend-r-squared (RSQUARE_T) filter to ensure only consistent, high-quality trends are selected.

## Concrete changes from the parent
1. **Integrated Corwin-Schultz spread as a microstructure-based alpha component.** — Added a spread estimation using log-high-low ratios to capture microstructure frictions, providing an independent edge that is less correlated with pure momentum.
2. **Applied an RSQUARE_T trend-consistency filter to the momentum signal.** — Filtering residual momentum by the R-squared of the trend ensures we only trade stocks with consistent, high-quality price paths, reducing the noise that drives high turnover.
3. **Increased decay horizon and consolidated signal components.** — Lengthening the decay horizon of the momentum component dampens signal volatility, directly addressing the high turnover and improving the factor's information horizon.

