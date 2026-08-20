# Factor `161cc7d6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2ea89340`; explore=`b5042fbc`; inspirations=`72be62d8`, `160bad77`

## Why this mutation
Used recent lineage insights regarding high signal turnover to introduce DECAYLINEAR smoothing on the abnormal volume component, while preserving the beneficial Parkinson/Amihud mechanism. Replaced raw ZSCORE with a robust RANK-based construction to stabilize the cross-sectional signals.

## Insights used
- [strategy_mutation][harmful][high]: The signal turnover (50.9) is excessively high, significantly penalizing fitness.
- [strategy_mutation][beneficial][high]: The 'rel_strength' signal is binary (sign of deviation from mean), causing abrupt rank changes. Replace with a smoother continuous measure like a ZSCORE of (c/price_ma - 1).
- [strategy_mutation][fragile][medium]: The Amihud proxy (ret/turnover) often exhibits extreme spikes on low-volume days despite EMA smoothing.

## Concrete changes from the parent
1. **Added DECAYLINEAR smoothing to the abnormal volume component.** — High churn often stems from volatile components like raw volume ratios. Smoothing this component with a decay function reduces the noise in the signal and lowers turnover costs.
2. **Replaced binary sign-based relative strength with a ZSCORE of (c/price_ma - 1).** — Binary signals cause abrupt switches in ranking at the threshold. Continuous scaling creates a smoother movement across the rank spectrum, reducing unnecessary turnover.
3. **Clipped the Amihud denominator with a small floor and applied ZSCORE to the final microstructure risk components.** — Outliers in the Amihud proxy were distorting the signal ranking. Z-scoring the components before aggregation normalizes their impact, improving the rank consistency.

