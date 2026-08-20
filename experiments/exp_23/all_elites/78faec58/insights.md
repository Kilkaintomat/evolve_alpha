# Factor `78faec58` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`12539f1a`; explore=`d73067c4`; inspirations=`344fed6a`, `24f29880`

## Why this mutation
This mutation preserves the momentum-reversal core while introducing a volume-price correlation signal to target price-pressure anomalies and lowering the signal smoothing window to reduce autocorrelation. These changes address observed style crowding and turnover issues, aiming for improved recency-weighted ICIR and lower churn.

## Insights used
- [strategy_mutation][beneficial][high]: The signal combines momentum, microstructure spreads, and overnight reversals. The high style_max_corr (0.794) indicates it is blending known anomalies; it should diversify into less-exploited signals like volume-based volatility term structure.
- [policy_bias_optimization][rigid][medium]: Factor autocorrelation (0.965) is excessive, leading to higher style crowding. Reducing the 21-bar DECAYLINEAR smoothing window would lower autocorrelation and potentially improve the recency-weighted RankICIR.
- [strategy_mutation][beneficial][high]: Improve selection_pnl by adding a volume-price correlation component (e.g., CORR(ret, volume, 20)). This would capture liquidity-driven price pressure, an underexplored mechanism compared to the current momentum-reversal blend.

## Concrete changes from the parent
1. **Integrated a volume-price correlation signal (CORR(ret, volume, 20)) with a 0.2 weight to capture liquidity-driven price pressure.** — Adding a cross-sectional volume-price interaction introduces a new structural anomaly that is less correlated with pure momentum, helping to diversify the style signature and improve selection quality.
2. **Reduced the final signal smoothing window from 21-day DECAYLINEAR to 12-day DECAYLINEAR.** — Lowering the decay horizon reduces the excessive factor autocorrelation (0.965) observed in the parent, making the signal more responsive to recent information and improving the recency-weighted ICIR.

