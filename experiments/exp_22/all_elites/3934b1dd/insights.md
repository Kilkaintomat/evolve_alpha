# Factor `3934b1dd` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`4cb576fd`; explore=`32f8bc63`; inspirations=`4823b4ba`, `31db0be0`

## Why this mutation
I am combining the high-conviction residual momentum from Parent 1 with microstructure mean-reversion signals and an overnight gap component to improve overall RankIC performance. The strategy integrates a dynamic volatility-scaling mechanism to preserve signal robustness across regime shifts as suggested by the insights.

## Insights used
- Factor autocorrelation is extremely high (0.996), indicating excessive persistence that likely masks short-term alpha signals.
- Replace the uniform USDRUB macro sign flip with a volatility-weighted macro interaction.
- Introduce a longer-term trend-following component (e.g., 20-day ROC) to complement the current reversal mechanism.

## Concrete changes from the parent
1. **Reduced WMA_CN smoothing window for trend signals while adding a multi-factor mean-reversion component; specifically, changed the trend smoothing from 60 to 30 days and integrated a 5-day return reversal.** — High autocorrelation (0.996) was suppressing fast alpha. Reducing the smoothing window increases responsiveness to short-term return deviations, while adding a reversal component diversifies the alpha source.
2. **Implemented volatility-relative overnight gap sentiment; specifically, calculated (open/prev_close - 1) * RANK(volume/rolling_mean_volume).** — Overnight gaps contain unique informational content separate from intraday price action. Scaling by relative volume ensures the signal captures institutional participation, improving alpha source diversity.

