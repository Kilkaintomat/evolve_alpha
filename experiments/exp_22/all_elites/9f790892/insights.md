# Factor `9f790892` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`12ee5c23`; explore=`ccd713a0`; inspirations=`c1e1f625`, `8d49ab97`

## Why this mutation
This factor merges the liquidity-conditioned structural momentum of Parent 1 with the gap-behavior decomposition suggested by Parent 2's insights. By replacing the unstable power-based scaling with a normalized liquidity-weighted momentum metric, we address the high turnover and MDD issues reported in the lineage.

## Insights used
- [turnover_optimization]
- [mechanism_mutation]
- [new_mechanism]

## Concrete changes from the parent
1. **Replaced non-linear power scaling with a liquidity-adjusted linear cross-sectional rank.** — The power operation was causing extreme sensitivity to outliers and high turnover; replacing it with a stable ranking of liquidity-adjusted momentum improves IC consistency.
2. **Incorporated overnight gap behavior by measuring the difference between opening gaps and intraday moves.** — Gap behavior is a structural alpha source on MOEX; this decomposition captures information that purely close-based momentum misses, helping reduce style correlation.
3. **Normalized momentum using a 20-bar volatility-weighted decay window.** — Extending the window and applying volatility scaling (Parkinson range) stabilizes the signal, reducing the churn and turnover penalty identified in Parent 1.

