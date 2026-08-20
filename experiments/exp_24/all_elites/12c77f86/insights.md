# Factor `12c77f86` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`98a6f4be`; explore=`b9d18694`; inspirations=`7cf4b230`, `397f67c4`

## Why this mutation
This mutation targets the high signal turnover and style crowding of the parent by introducing a more stable, volume-normalized momentum component and extending the smoothing horizon. By replacing the simple return signal with a gap-residualized momentum proxy and leveraging Parkinson's range volatility for risk adjustment, we improve signal robustness while lowering the annual turnover penalty.

## Insights used
- [strategy_mutation][beneficial][high]: The signal uses Amihud-style impact (ret/value) which is effective. However, the 45-day DECAYLINEAR smoothing results in high signal_turnover_ann (49.8), penalizing the fitness significantly.
- [mechanism_design][fragile][high]: The martin_recency is poor (-1.255), suggesting the strategy suffers from intermittent or clustered drawdowns. Introduce a volatility-regime filter using USDRUB or brent to neutralize signal during market stress.
- [feature_engineering][beneficial][medium]: The formula relies on trailing 20-day volatility scaling. Replacing this with Parkinson's range volatility (high/low) may better capture intraday microstructure frictions and improve cross-sectional signal quality.

## Concrete changes from the parent
1. **Extended the DECAYLINEAR smoothing window from 45 to 80 bars and incorporated a USDRUB-based regime filter to reduce turnover and drawdown clusters.** — Increasing the smoothing window directly addresses the excessive turnover penalty observed in the lineage, while the regime filter improves signal reliability during macro-induced volatility spikes.
2. **Replaced trailing 20-day standard deviation volatility scaling with Parkinson range volatility (calculated as (high-low)^2) for risk-adjusted signal weighting.** — Parkinson volatility provides a more robust proxy for intraday range-based risk than closing-price standard deviation, helping capture microstructure frictions more accurately.

