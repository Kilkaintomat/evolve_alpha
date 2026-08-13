# Factor `eb40344a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6c171880`; explore=`f2c5f967`; inspirations=`1cd8c57a`, `4ada76cd`

## Why this mutation
I am introducing a regime-switching mechanism using USDRUB trends to modulate signal strength, as suggested by the poor martin_recency. I am also reducing the EMA smoothing span to improve the information decay horizon and incorporating the Amihud illiquidity proxy to better capture idiosyncratic liquidity anomalies.

## Insights used
- turnover_optimization
- risk_adjustment
- mechanism_expansion

## Concrete changes from the parent
1. **Integrated an USDRUB-based regime-switching filter to modulate signal intensity.** — This addresses the poor martin_recency by conditioning the signal on macro-regime shifts, ensuring that alpha exposure is dampened during periods where USDRUB trends indicate heightened volatility or macro stress.
2. **Reduced EMA smoothing span and incorporated Amihud illiquidity ratio.** — Lowering the smoothing span from 60 to 20 improves responsiveness to alpha decay, while adding the Amihud ratio allows the model to differentiate idiosyncratic liquidity shocks, diversifying the mechanism beyond simple momentum.

