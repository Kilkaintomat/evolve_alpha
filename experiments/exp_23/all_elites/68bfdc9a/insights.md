# Factor `68bfdc9a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`692152ee`; explore=`b441db50`; inspirations=`fd5a3d45`, `30e09f4d`

## Why this mutation
This evolution replaces the high-churn Price/VWAP signal with a more robust regime-conditioned liquidity filter and Parkinson-volatility-adjusted mean reversion mechanism. By integrating RUONIA/USDRUB trends and extending the lookback period, we address the harmful turnover and signal decay while diversifying away from crowded momentum styles.

## Insights used
- [turnover_reduction][harmful][high]
- [mechanism_mutation][beneficial][high]
- [strategy_mutation][fragile][medium]
- [style_diversification][beneficial][medium]
- [parameter_tuning][rigid][medium]
- [performance_gap][harmful][high]

## Concrete changes from the parent
1. **Integrated macro-regime conditioning using RUONIA trends and USDRUB volatility to modulate signal intensity.** — Conditioning the signal sign based on macro-regime trends helps mitigate the performance decay observed in recent market periods (martin_recency improvement target).
2. **Replaced short-term Price/VWAP deviation with a volume-weighted mean reversion signal adjusted by Parkinson volatility.** — Using liquidity-weighted price dispersion improves structural robustness and reduces dependency on crowded momentum-like signals (style_max_corr reduction target).
3. **Increased lookback period for smoothing from 20 to 60 days using DECAYLINEAR to reduce signal volatility.** — Extending the lookback period stabilizes the ranking and targets the high annual turnover penalty (turnover_reg improvement target).

