# Factor `69c5c225` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a4bf7b6a`; explore=`cc92a648`; inspirations=`915e6589`, `8fe34191`

## Why this mutation
I am introducing a microstructure-based price-volume divergence metric to dampen the momentum correlation and improve the independence of the signal. By incorporating a macro-regime gate using USDRUB trends and applying cross-sectional ZSCORE normalization to the volume component, the factor gains robustness and better consistency in recent market regimes.

## Insights used
- [mechanism_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [performance_tuning][fragile][high]

## Concrete changes from the parent
1. **Integrated a VWAP-close divergence metric to capture intraday pressure and mitigate pure momentum correlation.** — Pure momentum signals (like 20-day returns) are highly saturated. Price-VWAP divergence captures short-term microstructure pressure, providing an uncorrelated source of alpha that improves the ranking signal's tail information.
2. **Implemented macro-regime conditioning by modulating the signal with the trend of USDRUB.** — The negative martin_recency score indicated poor recent performance stability. Conditioning the strategy on local currency risk (USDRUB) helps adapt exposure to domestic market shifts, improving consistency across regimes.
3. **Applied ZSCORE normalization to both the abnormal volume and the final composite signal.** — ZSCORE normalization ensures cross-sectional stationarity and prevents outliers in volume or price from dominating the final rank, leading to a higher ranking stability and lower signal turnover.

