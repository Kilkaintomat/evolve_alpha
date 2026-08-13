# Factor `beb40656` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`eab36a15`; explore=`c2a12adb`; inspirations=`5a782c31`, `b88f83eb`

## Why this mutation
The current model suffers from high turnover and volatility. By replacing the EMA smoothing with a decay-linear approach and refining the volume-price divergence, I expect to improve signal persistence and reduce execution costs.

## Insights used
- turnover_optimization
- mechanism_expansion

## Concrete changes from the parent
1. **Introduced a VWAP-divergence and abnormal volume interacton to capture flow-based alpha.** — Adding a volume-price imbalance component helps differentiate the factor from simple residual momentum and provides a more robust signal for institutional flow.
2. **Replaced the fixed EMA smoothing with a DECAYLINEAR normalization to improve signal persistence.** — DECAYLINEAR allows for a more controlled memory window that better matches the information decay observed in the market.

