# Factor `60b1746a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d0adbe5d`; explore=`725fe12f`; inspirations=`b65b2140`, `ab9b9cc9`

## Why this mutation
I am introducing a dual-layered signal that captures both short-term overnight gap mean reversion and medium-term beta-residualized momentum, using a liquidity-weighted volatility scalar to improve risk-adjusted returns. By combining these, I address the high turnover penalty observed in the lineage while simultaneously diversifying the alpha mechanism to reduce style correlation.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_reduction][harmful][high]
- [parameter_tuning][rigid][medium]

## Concrete changes from the parent
1. **Incorporated an overnight gap reversal component using open-to-close returns relative to the prior close.** — Overnight gaps often contain microstructure noise that mean-reverts intraday; adding this component captures this specific anomaly, diversifying the signal away from pure momentum.
2. **Replaced static Parkinson volatility with a liquidity-weighted volatility scalar, specifically using a 20-bar window.** — The lineage showed that 60-bar windows were too slow for volatility scaling; a 20-bar window improves responsiveness to rapid changes in market noise, improving risk-adjusted performance.
3. **Implemented a dual-stage signal decay using DECAYLINEAR(20) for the short-term gap and DECAYLINEAR(60) for the momentum component.** — This multi-stage smoothing allows the factor to capture fast-moving microstructure while keeping the overall signal stable enough to keep turnover within the penalty-efficient range.

