# Factor `2688ab59` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`8b4c3c51`; explore=`75b52fb2`; inspirations=`744ab6b8`, `acd4a731`

## Why this mutation
The parent program suffers from excessive turnover churn (52.4) despite moderate rank stability (0.952). By introducing a robust median-based volatility normalization and shifting to a longer-horizon EMA smoothing, we suppress noise-driven trade execution while preserving the core microstructure alpha signal.

## Insights used
- turnover_reduction
- signal_optimization
- parameter_tuning

## Concrete changes from the parent
1. **Introduce a median-based robust filter for abnormal volume and volatility normalizers to replace simple means.** — Simple arithmetic means are highly sensitive to outliers during market shocks, which lead to spurious alpha signals. Using medians improves the robustness of the liquidity and volatility normalization components, making the factor output more stable.
2. **Lengthen the EMA smoothing span from 35 to 60 days.** — Increasing the signal horizon specifically addresses the high 'turnover_reg' and 'signal_turnover_ann' metrics observed in the parent, reducing unnecessary churn without sacrificing the core predictive signal direction.
3. **Incorporate intraday price-range normalization using Parkinson Volatility as the primary scaling mechanism.** — Standardizing signal components by Parkinson Volatility provides a per-name risk-aware weighting that helps isolate microstructure inefficiencies from raw price movements during volatile regimes.

