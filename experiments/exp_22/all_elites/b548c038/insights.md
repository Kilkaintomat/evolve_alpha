# Factor `b548c038` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`58656ad8`; explore=`53e4ac03`; inspirations=`487ad80f`, `f2cc12a9`

## Why this mutation
I am introducing a robust turnover filter by replacing the raw high-churn signal with a decaying composite that balances alpha freshness with turnover cost. By combining residual momentum with a volatility-weighted microstructure signal, I aim to maintain high RankIC while stabilizing the book.

## Insights used
- The signal turnover (217.1) is high, significantly reducing fitness (turnover_reg: 0.543). The low rank autocorrelation (0.355) indicates excessive churn in the alpha signal. Increase smoothing windows for the composite signal.
- The volatility dampener (1.0 / (EMA(park, 10))) is too sensitive, leading to wide swings in signal weights. Use a more robust volatility estimate such as a 20-day Parkinson range or Garman-Klass estimator.

## Concrete changes from the parent
1. **Replaced the high-turnover raw additive signal with an EMA-smoothed composite factor.** — High signal turnover was identified as the primary drag on fitness; applying a 10-day EMA smoothing helps reduce unnecessary churning while preserving core alpha signals.
2. **Increased the volatility dampener lookback window to 20 days and applied a softer scaling.** — The 10-day window was too reactive to noise; a 20-day Parkinson range provides a more stable regime-adaptive scaling factor, improving Book stability.

