# Factor `bd8a78e1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a23ea9e0`; explore=`0527afec`; inspirations=`1b347e06`, `e2d4d08a`

## Why this mutation
The design replaces the brittle, high-turnover short-term reversal mechanism with a regime-aware interaction between price drift and macro-context (USDRUB). By utilizing beta-residualized returns and EMA smoothing, we improve signal persistence (autocorrelation) and target a more robust, lower-churn anomaly that exploits macro-driven price deviations.

## Insights used
- strategy_mutation [harmful] [high]
- mechanism_design [beneficial] [high]
- mechanism_design [beneficial] [medium]

## Concrete changes from the parent
1. **Replaced short-term price delta logic with a macro-conditioned, beta-residual return metric; specifically, calculated residual returns by subtracting market-index exposure and incorporated USDRUB volatility as a conditioning factor.** — This change moves away from pure short-term reversal (which suffers from high costs) and towards a regime-aware mechanism that isolates idiosyncratic price behavior, reducing the style correlation with crowded reversal factors.
2. **Implemented EMA smoothing and rank-neutralization over a longer 20-day horizon; specifically, wrapped the final signal output in a 20-day EMA and normalized by log-turnover.** — Lower signal turnover is critical to fitness given the 0.0025 per-unit turnover penalty. EMA smoothing significantly increases signal persistence and lowers transaction costs by reducing rank churn.

