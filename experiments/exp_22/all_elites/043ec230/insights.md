# Factor `043ec230` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c9ecddd6`; explore=`06fa9f94`; inspirations=`3f834344`, `8b7ac96e`

## Why this mutation
I am introducing a faster microstructure signal by shortening the DECAYLINEAR smoothing window to 10 days to capture alpha decay more effectively, addressing the high signal autocorrelation observed. I am also incorporating a dynamic volatility-adjusted gap signal to better capture intraday mean reversion, compensating for the stale residual momentum component identified in the lineage.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.96) indicates excessive stability; while it lowers turnover, it misses fast alpha. Reduce DECAYLINEAR(..., 30) window to 10-15 to improve signal responsiveness and RankIC decay.
- [strategy_mutation][beneficial][high]: Factor martin_recency is -2.651, indicating inconsistent performance across blocks. Introduce a regime-switching mechanism using RUONIA or market volatility (mkt_ret std) to dampen the signal during high-volatility regimes.
- [strategy_mutation][fragile][high]: Current residual momentum uses a long beta window (63d). The low rank_icir_recency (-0.21) suggests this momentum is stale. Pivot to shorter windows (20d-40d) for residual estimation to improve recent performance.

## Concrete changes from the parent
1. **Shortened the final smoothing window from 30 to 12 days to reduce lag and capture faster alpha.** — High signal autocorrelation (0.96) suggested the strategy was too sluggish; reducing the smoothing window improves signal responsiveness and RankIC decay.
2. **Reduced the beta estimation window from 63d to 30d and introduced a volatility-scaling multiplier based on current versus trailing market volatility.** — Shorter beta windows improve estimate recency for faster-moving markets, and dynamic volatility scaling dampens exposure during regime-shifts, improving consistency.

