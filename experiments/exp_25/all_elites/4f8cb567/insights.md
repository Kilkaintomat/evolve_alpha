# Factor `4f8cb567` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`39ca3e48`; explore=`72be62d8`; inspirations=`2570b99c`, `a1b6756c`

## Why this mutation
The mutation replaces the saturated trend-following momentum mechanism with a macro-microstructure hybrid. By combining VWAP-based liquidity frictions with USDRUB currency momentum, the factor targets regime-specific alpha while diversifying away from canonical price-trend clones.

## Insights used
- The current SLOPE_T(TS_MEAN(c, 12), 12) is a style-heavy momentum indicator (style_max_corr 0.813). Transition to a liquidity-based mechanism using volume or turnover residuals to improve style diversity.
- Introduce macro-conditioned tilts using USDRUB changes. The current model lacks exogenous context; interacting price trends with FX momentum can capture regime-specific alpha.
- Integrate VWAP_pressure or abnormal volume metrics to capture intraday frictions, as the current price-trend model is saturated in the archive.

## Concrete changes from the parent
1. **Integration of exogenous macroeconomic context via FX momentum (USDRUB) to condition existing price-based signals.** — Adding macro factors like USDRUB momentum helps capture regime-dependent price behaviors, reducing reliance on pure asset-specific price trends and improving signal robustness in diverse market phases.
2. **Replaced simple price-slope momentum with a microstructure-liquidity interaction (VWAP-pressure) as the primary cross-sectional mechanism.** — Microstructure signals like VWAP-pressure provide a behavioral source of alpha (intraday price exhaustion/mean reversion) that is distinct from the saturated momentum styles, helping lower the style_max_corr.

