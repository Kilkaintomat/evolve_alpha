# Factor `13d8cfb5` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`cc44f498`; explore=`5e216568`; inspirations=`9b6f20b7`, `666b7b94`

## Why this mutation
The previous signal was overly reliant on high-turnover microstructure proxies and lacked robust path-quality filtering, contributing to excessive churn and poor Martin ratios. I introduced a path-quality filter via trend R^2 and replaced the redundant beta-neutralization with a volume-conditioned reversal mechanism to better align with the non-cloned style anchors.

## Insights used
- [strategy_mutation][harmful][high]: Factor churn is excessive (signal_turnover_ann=227.3) vs autocorr=0.037. Current DECAYLINEAR(60) is insufficient for stability. Increase decay window to 120-250 and replace SLOPE_T with a longer-term trend signal.
- [strategy_mutation][fragile][high]: Negative martin_recency (-5.02) suggests intermittent performance. Introduce a path-quality filter (e.g., trend R^2) to ensure the signal only ranks stocks with persistent, well-behaved price paths.

## Concrete changes from the parent
1. **Replaced short-term microstructure divergence slope with a longer-horizon volume-weighted price trend using 120-day DECAYLINEAR smoothing.** — High churn was primarily driven by aggressive short-term signal processing; lengthening the decay window and switching to volume-weighted trends improves signal persistence and lowers trading costs.
2. **Added a path-quality filter using RSQUARE_T(close, 20) to modulate signal strength.** — Integrating a trend-stability metric ensures that only stocks with consistent directional behavior contribute to the ranking, directly addressing the poor Martin ratio and intermittent performance of previous versions.

