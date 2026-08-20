# Factor `2d0b64b2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`72be62d8`; explore=`3033a7e3`; inspirations=`584d3ae3`, `8244097e`

## Why this mutation
This model integrates microstructure-based alpha by combining abnormal turnover signals with macro-conditioned momentum. By replacing the stale, momentum-heavy SLOPE_T mechanism with a volatility-normalized, macro-interactive signal, I aim to reduce style correlation while improving response speed.

## Insights used
- The current SLOPE_T(TS_MEAN(c, 12), 12) is a style-heavy momentum indicator (style_max_corr 0.813). Transition to a liquidity-based mechanism using volume or turnover residuals to improve style diversity.
- Introduce macro-conditioned tilts using USDRUB changes. The current model lacks exogenous context; interacting price trends with FX momentum can capture regime-specific alpha.
- Combine the residual-momentum signal with an 'abnormal turnover' factor (turnover / TS_MEAN(turnover, 60)) to capture institutional liquidity shocks which are currently ignored.

## Concrete changes from the parent
1. **Integration of abnormal turnover metrics for microstructure alpha; specifically calculated as current turnover divided by a 60-day moving average.** — Abnormal turnover identifies institutional liquidity shocks that are often precursors to price reversals or trend exhaustion, providing a non-price-based mechanism to diversify alpha.
2. **Macro-conditioned regime filter; specifically interacting the asset's price slope with the recent trend (60-day) of USDRUB.** — Connecting asset performance to exogenous macroeconomic trends (FX) helps the model adapt to regime shifts, improving robustness beyond simple price-only momentum.
3. **Volatility-based signal normalization using the Parkinson range; specifically dividing the signal by a 20-day EMA of scaled range volatility.** — Normalization by Parkinson range volatility ensures that the signal weights are not dominated by high-variance noise, improving risk-adjusted performance and reducing drawdown.

