# Factor `5f383fdb` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`ab3cc281`; explore=`069fda4a`; inspirations=`4adcf804`, `78f396d3`

## Why this mutation
This model transitions from simple price-volatility to a microstructure-informed signal by integrating turnover-normalized price pressure and market beta-neutralization. By replacing raw price deltas with volume-weighted price deviations and incorporating a 252-day residual return correction, we improve both signal stability and cross-sectional predictability.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][harmful][high]
- [threshold_tuning][fragile][medium]

## Concrete changes from the parent
1. **Implemented market beta-neutralization using a 252-day rolling regression.** — Subtracting the market-beta residual reduces sensitivity to index-wide movements that do not capture stock-specific alpha, addressing the negative beta-neutral book PnL observed in parent programs.
2. **Replaced raw magnitude signals with turnover-normalized price pressure metrics.** — Using volume-weighted price anomalies (e.g., (close - vwap) / vwap) effectively captures institutional liquidity flow and reduces churn caused by noise-prone raw price spikes.

