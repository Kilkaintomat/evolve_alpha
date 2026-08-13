# Factor `cb81f7a3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3e304395`; explore=`d7390f6d`; inspirations=`3f7be14a`, `983cedba`

## Why this mutation
This mutation preserves the structural strengths of the volume-based anomaly while integrating a microstructure 'VWAP pressure' signal to improve predictive edge. By incorporating decay smoothing, we address the turnover regularizer penalty which previously constrained performance.

## Insights used
- The current factor relies on simple return-volume interaction. Implement a 'VWAP pressure' mechanism (close/vwap - 1) which captures microstructure leakage and is distinct from the saturated residual-momentum style (style_max_corr 0.183).
- Rank autocorrelation is low (0.475). Introducing a DECAYLINEAR or EMA on the final factor output will slow the ranking, reducing turnover and potentially improving the Martin ratio.
- The use of USDRUB trend as a global scalar is likely overfitting. Use asset-specific macro exposure by regressing individual stock returns against USDRUB changes (REGBETA) instead of a global trend interaction.

## Concrete changes from the parent
1. **Implemented VWAP pressure mechanism (close/vwap - 1) to capture microstructure-driven price inefficiencies.** — VWAP pressure captures price leakage relative to intraday liquidity, providing an alpha source distinct from standard return momentum, which helps lower style_max_corr.
2. **Integrated asset-specific macro loading using REGBETA of returns on USDRUB changes.** — Replacing global trends with asset-level beta loadings reduces noise and captures individual sensitivities to FX shocks, improving signal quality across the cross-section.
3. **Applied DECAYLINEAR smoothing (60-day) to the final composite signal.** — Smoothing the signal reduces extreme daily churn, directly lowering the turnover regularizer and improving the Martin ratio by ensuring more stable positions.

