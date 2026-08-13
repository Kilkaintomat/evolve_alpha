# Factor `96a37e75` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`068e918b`; explore=`9678f328`; inspirations=`c9245bc9`, `3f84371b`

## Why this mutation
I am stabilizing the turnover by increasing the EMA window to reduce churn, while incorporating a volatility-scaled component to improve the structural risk-adjustment as suggested by parent insights. This balance preserves the alpha-generating microstructure components while addressing the excessive signal churn identified in the lineage.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Increased EMA signal smoothing window from 12 to 25 to lower turnover.** — Signal turnover was excessively high (56.4) due to a 12-day EMA. Increasing to 25 provides more stability without overly lagging the alpha.
2. **Introduced a reciprocal volatility-scaled dampener based on daily range.** — Adding a 1/(1+Rank(Volatility)) term introduces a low-volatility tilt, helping to reduce the MDD and improve the risk-adjusted returns (Martin ratio).

