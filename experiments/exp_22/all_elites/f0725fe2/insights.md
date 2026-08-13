# Factor `f0725fe2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bc3d0f34`; explore=`83209f0f`; inspirations=`afd52c02`, `bad8bbe5`

## Why this mutation
I am introducing a multi-regime signal that balances the momentum component with a volume-weighted overnight gap to restore the informational edge lost in previous iterations. By replacing aggressive scaling with a robust ZSCORE normalization, I improve the signal's cross-sectional stability and reduce the high turnover that negatively impacted fitness.

## Insights used
- [strategy_mutation][beneficial][medium]
- [turnover_optimization][beneficial][high]
- [parameter_tuning][rigid][medium]

## Concrete changes from the parent
1. **Integrated an overnight gap component and applied ZSCORE normalization for scaling.** — Adding an overnight gap captures microstructure information distinct from momentum, while ZSCORE prevents the volatility term from causing extreme signal scaling, thereby improving stability.
2. **Increased EMA windows for momentum and gap components.** — Expanding windows from 10/20 to 60/120 suppresses noise and aligns the factor with longer-term trends, addressing the high signal turnover found in recent lineage.

