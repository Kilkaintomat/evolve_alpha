# Factor `7235714f` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`2d3a2067`; explore=`6a5351b1`; inspirations=`f741e897`, `33b65ff2`

## Why this mutation
The current model fails due to excessive signal turnover and low predictive power. I am replacing the noisy individual spread/momentum components with a robust, volume-weighted intraday-overnight decomposition and Parkinson range normalization to stabilize the factor distribution and minimize churn.

## Insights used
- Introduce a macro-conditioning mechanism.
- Introduce a decay-based smoothing or increase window lengths to reduce rank_autocorr.
- Introduce separate open-to-close (intraday) and close-to-open (overnight) components as distinct alpha sources.

## Concrete changes from the parent
1. **Implemented a dual-component signal: Overnight Gap (close-to-open) and Intraday VWAP divergence (open-to-close), each scaled by Parkinson range volatility.** — Separating overnight and intraday alpha sources improves signal independence and diversity, while Parkinson range normalization provides more stable volatility-scaling than simple standard deviation.
2. **Added a macro-conditioning filter using the 20-day trend of USDRUB to modulate signal exposure.** — Conditioning on macro regimes helps avoid signal decay during periods of high market stress, addressing the poor Sharpe and Martin ratios.
3. **Replaced high-churn EMA windows with 60-day DECAYLINEAR smoothing for all components.** — DECAYLINEAR smoothing provides a more robust, persistent signal than EMA, directly addressing the turnover regularizer penalty.

