# Factor `285eff49` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`96233962`; explore=`48bd08d9`; inspirations=`51d9f814`, `5f9c05c9`

## Why this mutation
This model addresses high turnover and low RankIC by replacing a noisy, high-frequency price-volume correlation with a more stable, microstructure-based liquidity proxy. We incorporate overnight-intraday decomposition to target persistent gap anomalies and employ ZSCORE to ensure robust cross-sectional ranking while mitigating the impact of extreme outliers.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_shift][harmful][high]
- [new_mechanism][beneficial][medium]

## Concrete changes from the parent
1. **Replaced high-frequency price-quantile signals with a decomposed overnight-intraday liquidity-drift factor.** — High turnover in previous models was caused by relying on short-term price quantiles; moving to an overnight-drift mechanism integrated with turnover-weighted volume provides a more persistent signal that is less prone to extreme churn.
2. **Implemented ZSCORE normalization to replace binary rank thresholds.** — Binary thresholding creates 'all-or-nothing' weight changes that increase turnover; ZSCORE provides a smooth, relative signal that is more effective for long-only book construction.

