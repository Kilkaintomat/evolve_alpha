# Factor `042126ef` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bd6c82fe`; explore=`daebda2b`; inspirations=`10e6b45d`, `c49d9ad1`

## Why this mutation
The current momentum-based mechanism exhibits high style correlation and excessive autocorrelation. By introducing a volume-price divergence signal (VWAP-close deviation) and shortening the smoothing window, we increase responsiveness and reduce redundancy.

## Insights used
- [strategy_mutation] (beneficial) (high)
- [mechanism_overshadowing] (rigid) (high)
- [signal_tuning] (beneficial) (high)

## Concrete changes from the parent
1. **Replaced the redundant 120-day momentum signal with a shorter-horizon VWAP-price divergence mechanism (20-day horizon).** — This reduces style overlap with standard momentum factors (style_max_corr) and improves responsiveness to microstructure shifts, directly addressing the high autocorrelation observed in the parent.
2. **Added a volume-weighted liquidity filter (VWAP-close ratio) to prioritize names with persistent trend alignment.** — Incorporating volume-price interactions adds a structural alpha source that supplements pure momentum, helping differentiate the factor from simple clones.

