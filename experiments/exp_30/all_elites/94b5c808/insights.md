# Factor `94b5c808` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`96233962`; explore=`5f9c05c9`; inspirations=`51d9f814`, `ee04f8aa`

## Why this mutation
I am shifting from simple price-quantile signals to a decay-weighted volume-price divergence mechanism to capture microstructure frictions while reducing high signal turnover. By incorporating overnight gap reversal and VWAP-close divergence, I aim to diversify the alpha source beyond crowded momentum patterns.

## Insights used
- [strategy_mutation][harmful][high]: Current turnover (1030.8) is excessively high, destroying fitness (turnover_reg 2.577).
- [mechanism_shift][harmful][high]: The factor is highly correlated with momentum (style_max_corr 0.885). Avoid simple price-based ratios.
- [new_mechanism][beneficial][medium]: Introduce an overnight-intraday decomposition.

## Concrete changes from the parent
1. **Implemented a volume-weighted VWAP-close divergence signal to replace price-only quantile metrics.** — Price-based quantile factors are prone to momentum crowding and high turnover. Using VWAP-close divergence captures intraday liquidity pressure and institutional conviction, which provides a more robust and persistent signal structure.
2. **Integrated an overnight gap reversal mechanism with decay-weighted smoothing.** — Overnight gaps often overreact to news, creating mean-reversion opportunities. Applying DECAYLINEAR smoothing over 90 bars ensures the signal remains stable and reduces the turnover penalty, directly addressing the high turnover observed in previous iterations.

