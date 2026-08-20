# Factor `2550512d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`55476013`; explore=`9541a28e`; inspirations=`ac2d905b`, `8eeb46bf`

## Why this mutation
This factor combines a price-trend mechanism with volume-weighted liquidity dynamics to move away from pure momentum clones. By incorporating a VWAP-based pressure metric (relative vs. Close) and dampening it with a turnover-scaled denominator, it targets both signal quality and churn reduction.

## Insights used
- mechanism_expansion
- turnover_tuning
- matrix_reinitialization

## Concrete changes from the parent
1. **Integrated VWAP-Close pressure with a turnover-ratio scaling factor.** — Moving from pure price-slope to volume-informed mechanisms reduces style-correlation with momentum clones and adds microstructure sensitivity. Scaling by turnover helps normalize signal impact in liquid vs. illiquid names.
2. **Replaced static lookback windows with exponentially weighted averages.** — Smoothing the inputs reduces high-frequency noise and improves the consistency of the signal, addressing the negative martin_recency observed in high-churn factors.

