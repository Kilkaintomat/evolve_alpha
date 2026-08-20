# Factor `6c467dc0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6d024b73`; explore=`a4c7a7ce`; inspirations=`ce84ef55`, `63e56bc4`

## Why this mutation
The mutation replaces the standard stochastic oscillator with a microstructure-based price-volume divergence indicator, incorporating EMA for signal smoothing to reduce turnover as suggested by generation statistics. I introduced a volume-weighted residual price signal normalized by volatility and liquidity context, ensuring compliance with the 'no-look-ahead' and 'prefix-replay' safety rules while targeting lower style-correlation.

## Insights used
- [strategy_mutation][beneficial][high]: Exploit intraday microstructure by replacing the close-based channel with a range-adjusted indicator using (close - vwap) normalized by (high - low).
- [strategy_mutation][beneficial][medium]: The high signal_turnover_ann (84.8) penalizes fitness. Use WMA_CN on the current factor output to penalize high-frequency noise and increase the effective signal holding period.
- [mechanism_diversity][harmful][high]: The current factor (OBV-style volume-price flow) overlaps with style anchors (style_max_corr=0.779). Mutation should introduce fundamentally different data fields.

## Concrete changes from the parent
1. **Replaced price-channel indicator with a microstructure liquidity-divergence indicator (close - vwap) / (high - low).** — Targets intraday microstructure mispricing rather than pure momentum, reducing correlation with standard style anchors.
2. **Applied EMA smoothing to the signal output using the WMA_CN helper.** — Reduces high-frequency noise and portfolio turnover, directly addressing the excessive turnover penalty observed in the lineage.

