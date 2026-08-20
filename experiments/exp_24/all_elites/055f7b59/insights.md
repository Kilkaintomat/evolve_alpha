# Factor `055f7b59` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`926bd9cd`; explore=`23b0995b`; inspirations=`6225a488`, `1c407a9a`

## Why this mutation
Integrate volume-price interaction and regime-adaptive smoothing to move away from saturated price-momentum families. By combining volume-based liquidity signals with a 20-day slope and EMA decay, we create a more stable, lower-turnover mechanism that exploits lead-lag dynamics.

## Insights used
- [mechanism_diversification][beneficial][medium]
- [new_mechanism][beneficial][high]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Implemented a volume-price interplay mechanism using turnover and close-price trends.** — Moving from pure price-based momentum to volume-informed anomalies diversifies the style signature and reduces clone risk.
2. **Incorporated EMA(lambda=0.1) smoothing to increase signal decay horizon and reduce turnover.** — High churn erodes fitness via turnover regularizer; exponential smoothing stabilizes signals across low-liquidity regimes.
3. **Applied cross-sectional ZSCORE to normalize the signal before final ranking.** — Standardization ensures the factor is robust to outliers and cross-sectional scale variations.

