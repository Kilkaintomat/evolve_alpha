# Factor `5eaa9141` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`ac284af0`; explore=`7ddba2c7`; inspirations=`08f2b4f5`, `b46e361e`

## Why this mutation
I introduced a non-linear blending mechanism using the inverse of rolling cross-sectional variance to prioritize signal components by reliability, replacing the rigid static weighting. Additionally, I shortened the EMA smoothing window to 5 days to reduce lag and better capture short-term alpha, while maintaining structural macro-modulation to control style correlation.

## Insights used
- turnover_reduction
- signal_blending
- mechanism_expansion

## Concrete changes from the parent
1. **Implemented adaptive signal blending using the inverse of rolling cross-sectional variance for dynamic component weighting.** — Static weights are rigid; by weighting components by their cross-sectional reliability (inverse variance), the factor automatically favors components that are currently generating consistent differentiation across the universe.
2. **Reduced EMA smoothing window from 20 to 5 days to increase responsiveness to short-term alpha.** — Excessive smoothing via 20-day EMA masked faster reversals; a 5-day horizon balances responsiveness with the need for sufficient signal persistence in a beta-neutral book.

