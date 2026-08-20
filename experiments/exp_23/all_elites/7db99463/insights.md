# Factor `7db99463` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`838a6b72`; explore=`8481d939`; inspirations=`9c8935ff`, `a6fd7e09`

## Why this mutation
I am shifting the mechanism from a high-turnover microstructure-fused signal to a structural regime-modulated momentum factor. By incorporating a volume-weighted institutional pressure component (VWAP pressure) alongside a long-term decay residual momentum and scaling by a more robust volatility measure, I aim to restore signal persistence and improve the Martin ratio while reducing turnover.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [threshold_tuning][fragile][medium]

## Concrete changes from the parent
1. **Integrated an institutional price-pressure component (VWAP-close divergence) scaled by turnover, and normalized by a long-term Parkinson range volatility measure.** — This identifies institutional accumulation/distribution patterns that persist longer than the previous high-frequency microstructure noise, helping to stabilize turnover.
2. **Replaced short-horizon momentum with long-decay (252-day) residual momentum, modulated by a dual-volatility macro regime filter (USDRUB+BRENT).** — Long-lived trends are less susceptible to daily execution costs; combining macro volatility scaling preserves capital during regime-shifting volatility spikes.
3. **Applied a cross-sectional Z-score normalization followed by final ranking to ensure consistent distribution and mitigate outlier influence.** — Standardized inputs prevent extreme signal values derived from macro-volatility scaling, ensuring more robust ranking across different market phases.

