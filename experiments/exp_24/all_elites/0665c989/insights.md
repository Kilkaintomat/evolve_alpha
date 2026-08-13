# Factor `0665c989` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0ce8174a`; explore=`e083dec7`; inspirations=`19db83bc`, `72c92738`

## Why this mutation
The existing strategy demonstrates strong signal quality at the core but suffers from high volatility and turnover. By replacing the reactive 20-bar volatility dampener with a 60-bar Parkinson-based range volatility and introducing a residualization step to neutralize market beta, I expect to achieve more consistent performance and improve the B2 (beta-neutral) metrics.

## Insights used
- performance_diagnostic
- parameter_tuning
- feature_engineering

## Concrete changes from the parent
1. **Replaced the fast 20-bar realized volatility dampener with a longer 60-bar Parkinson range volatility measure.** — Aligning the dampener window to 60 days matches the structural trend consistency window and provides a smoother, less reactive regime filter, which reduces unnecessary turnover and prevents signal spikes.
2. **Introduced a beta-neutralization step for component returns using REGBETA.** — The B2 performance metrics were poor, suggesting the factor was capturing market beta. Residualizing the factor components against market returns ensures the final ranking reflects stock-specific alpha.

