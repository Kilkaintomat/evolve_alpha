# Factor `82a8dd39` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cb5b8da5`; explore=`8baa777a`; inspirations=`c2f94429`, `9a64a520`

## Why this mutation
The current factor suffers from high turnover and style-crowding. I am introducing a liquidity-aware gating mechanism and an overnight-intraday spread component to capture independent informational anomalies while reducing churn.

## Insights used
- strategy_mutation[beneficial][high]: High signal turnover (117) and rank_icir (0.138) indicate excessive churn. Reduce turnover by increasing the smoothing window of the trend component (e.g., DECAYLINEAR to 252+).
- mechanism_expansion[beneficial][medium]: Add an overnight gap component (open/close) to the microstructure filter. Current close-to-vwap is weak; divergence between overnight gaps and daytime trends is a distinct, underexplored anomaly.

## Concrete changes from the parent
1. **Increased trend component smoothing and incorporated an overnight gap factor.** — Extending the DECAYLINEAR lookback to 252 bars reduces high-frequency signal noise. Adding the overnight gap (open/close) provides a complementary, low-correlation alpha source to momentum.
2. **Enhanced volatility and liquidity gating using turnover-adjusted Parkinson volatility.** — Integrating turnover-based liquidity filters ensures that capital allocation is restricted to names with sufficient depth to absorb execution, which is crucial for reducing MDD and improving execution efficiency.

