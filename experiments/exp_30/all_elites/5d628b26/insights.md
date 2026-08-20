# Factor `5d628b26` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`5f9c05c9`; explore=`39b8ab94`; inspirations=`51d9f814`, `24897946`

## Why this mutation
The signal turnover penalty is the primary fitness drag. I replaced the short-window EMA(10) with a DECAYLINEAR(90) filter to enforce longer-term signal persistence, and replaced the raw product of divergence and momentum with a rank-based additive combination to reduce noise sensitivity.

## Insights used
- turnover_reduction
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced the 10-bar EMA with a 90-bar DECAYLINEAR smoothing filter.** — The previous EMA(10) was too responsive to intraday noise, leading to extreme signal turnover. Increasing the window to 90 bars and using linear decay enforces persistence, which is critical for reducing commissions in the T+1 execution model.
2. **Transitioned from a product of signals to an additive, rank-normalized combination.** — Multiplicative interactions can amplify outliers and noise in the cross-section. By normalizing components via ZSCORE before addition, we ensure the alpha is driven by the relative rank across the universe rather than magnitude-based outliers.

