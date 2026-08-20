# Factor `984f91c3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`44c94f0c`; explore=`b64be66d`; inspirations=`eb40344a`, `aa5e0641`

## Why this mutation
I am shifting the factor towards a higher-signal-to-noise microstructure balance by reducing excessive EMA smoothing and integrating a rank-based stability filter. This strategy aims to rectify the high turnover (118.1) and poor recency-weighted returns observed in the parent while maintaining its positive Sharpe trajectory.

## Insights used
- [strategy_mutation][beneficial][high]: The signal uses a 252-day EMA for smoothing, which is too slow (Autocorr 0.731). Reduce EMA window to 20-60 days to better capture recent alpha and improve RankICIR.
- [turnover_optimization][fragile][medium]: Annual turnover (118.1) is high, resulting in a 0.295 penalty. The current EMA(252) smoothing is inefficient. Introduce a stronger rank-based decay or reduce turnover by capping signal volatility.
- [strategy_mutation][beneficial][high]: Marting_recency (-4.507) is poor, suggesting the factor performance is unstable across time. Add a cross-sectional rank of the trailing 126-bar return stability (RSQUARE_T) as a filter to the final composition.

## Concrete changes from the parent
1. **Reduced EMA smoothing window from 252 to 40 days to increase factor responsiveness.** — The 252-day window was causing excessive lag and high turnover due to inefficient signal capture; moving to 40 days balances recent alpha capture with sufficient noise filtering.
2. **Integrated an RSQUARE_T (126-day) stability filter into the signal composition.** — Scaling by return stability (R-squared of a time-series regression) prioritizes consistent trends over volatile noise, which should improve the Martin Recency and damp down drawdowns.

