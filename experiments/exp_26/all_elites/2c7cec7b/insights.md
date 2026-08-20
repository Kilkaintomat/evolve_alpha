# Factor `2c7cec7b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`53e2ed4b`; explore=`93e50340`; inspirations=`776b9f9d`, `f8083eb8`

## Why this mutation
Increased EMA window to 60 days to reduce signal churn and lower turnover regularizer, addressing the high signal_turnover_ann. Incorporated an overnight gap mechanism as a new alpha signal to improve RankIC and decorrelate from existing price-pressure signals.

## Insights used
- The ic_decay_horizon is 1.0, meaning the signal information vanishes in a day. The agent should increase the EMA smoothing window (currently 8) to capture lower turnover and longer-term alpha persistence.
- Introduce a new mechanism: overnight vs intraday gaps. Use (open - prev_close) as a predictor, as the current microstructure/liquidity signals are not yielding sufficient residual IC.
- Signal churn is driven by cross-sectional ranking instability. Replace the raw ZSCORE with a rank-based transform (e.g., quantile-based mapping) to clip outliers and reduce the impact of transient volatility on signal magnitude.

## Concrete changes from the parent
1. **Increased EMA smoothing window from 20 to 60 days for all final signals.** — Extending the smoothing window directly targets the high signal turnover and turnover penalty, forcing the model to rely on persistent, longer-term structural signals rather than daily noise.
2. **Added overnight gap component (open/prev_close - 1) normalized by local volatility.** — The gap signal adds a new dimension of alpha (overnight information diffusion) that is distinct from the intraday microstructure pressure signals, diversifying the alpha sources.
3. **Replaced ZSCORE with RANK normalization for signal components.** — Rank normalization is more robust to outliers than ZSCORE, ensuring that extreme price or volume moves do not distort the cross-sectional ranking, leading to more stable factor values.

