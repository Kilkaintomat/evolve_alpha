# Factor `39f5bbee` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`e40fdb86`; explore=`bc28df45`; inspirations=`f6b662a2`, `fe370152`

## Why this mutation
I am combining the microstructure-liquidity focus from Parent 2 with a more reactive temporal structure to improve the low RankICIR observed in its lineage. By replacing the over-damped 60-day EMA with a faster 20-day decay, and introducing a volume-turnover interaction term, I expect better adaptation to recent market volatility while maintaining the desired low-turnover properties.

## Insights used
- [parameter_optimization][rigid][high]: High factor_autocorr_raw (0.997) indicates extreme signal persistence. While this keeps turnover low, it likely causes the signal to miss short-term micro-regime shifts. Reduce the 60-bar EMA window to increase responsiveness.
- [strategy_mutation][beneficial][high]: Incorporate volume or value metrics (e.g., volume-weighted return or turnover ratio) to capture liquidity-based anomalies distinct from pure price momentum.
- [threshold_tuning][fragile][medium]: The signal combines three components additively via multiplication. Given the low RankIC (0.0058), the normalization of these components is likely unbalanced. Scale each component via ZSCORE before multiplying.

## Concrete changes from the parent
1. **Reduced the smoothing window from 60 to 20 days and applied ZSCORE normalization to individual signal components.** — The previous 60-day window led to excessive signal inertia and missed micro-regime shifts. ZSCORE normalization prevents scale imbalances between disparate inputs like price-pressure, volume-turnover, and volatility, ensuring they contribute equally to the final alpha.
2. **Integrated a liquidity-volume turnover feature as an alternative to simple value-volume impact bias.** — Replacing the raw impact bias with a turnover-based liquidity measure captures trading activity more dynamically, helping to diversify the mechanism away from pure momentum and toward liquidity-based anomalies.

