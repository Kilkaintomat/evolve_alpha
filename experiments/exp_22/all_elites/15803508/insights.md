# Factor `15803508` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`94dd670d`; explore=`92f0cc81`; inspirations=`a1227964`, `6c467dc0`

## Why this mutation
This model blends the high-frequency price-volume divergence mechanism with structural smoothing to address the excessive turnover and low information decay seen in the parent factor. By integrating volume-weighted relative strength and applying a rolling EMA, we aim to stabilize the ranking while capturing microstructure friction consistent with the 'price-volume interplay' insight.

## Insights used
- [strategy_mutation][harmful][high]: High signal turnover incurs a 0.39 penalty, eroding fitness.
- [mechanism_expansion][beneficial][high]: Exploit the 'price-volume interplay' by using (vwap-close)/close * volume.
- [threshold_tuning][harmful][medium]: Introduce a smoothing EMA or SMA over the factor to increase rank persistence.

## Concrete changes from the parent
1. **Introduced a volume-weighted price divergence metric.** — By scaling the VWAP-close divergence by relative trading volume, we better isolate liquidity-driven moves and improve signal quality for cross-sectional ranking.
2. **Applied an EMA-based smoothing layer to the final factor.** — The original mechanism was too reactive, leading to excessive turnover. Smoothing the final factor with a 10-day EMA significantly increases rank persistence and reduces the turnover penalty.

