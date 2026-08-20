# Factor `5d30dc9d` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`fd1379de`; explore=`6b06d350`; inspirations=`f5cc5e9f`, `1fe96117`

## Why this mutation
I am combining the structural stability of the residual momentum backbone with the microstructure signals of the recent exploration-focused child. To address the identified high turnover metric, I am applying exponential smoothing on the final factor and residualizing components against market returns to improve the B2-Sharpe.

## Insights used
- turnover_reduction
- risk_management
- mechanism_design

## Concrete changes from the parent
1. **Added exponential smoothing (EMA) to the final composite signal.** — High turnover (261.3) was a major fitness detractor; smoothing the signal reduces daily churn while preserving the underlying alpha information.
2. **Residualized microstructure and gap components against market returns.** — Negative B2-Sharpe indicates the factor is inadvertently tracking market beta; using REGBETA for neutralization ensures the factor captures pure stock-specific alpha.
3. **Introduced USDRUB-trend macro-modulation.** — Macro-modulation (like USDRUB trend interaction) adds regime-awareness, reducing volatility during market stress and improving cross-sectional persistence.

