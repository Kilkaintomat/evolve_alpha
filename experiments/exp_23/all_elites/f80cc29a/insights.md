# Factor `f80cc29a` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`65992e8d`; explore=`1a05e225`; inspirations=`962ea109`, `9356c710`

## Why this mutation
To improve style_max_corr and address inconsistent Martin ratio, I am replacing the standard momentum mechanism with a microstructure-based Liquidity/Volatility interaction. By estimating Corwin-Schultz spreads to capture friction and normalizing with a volatility-dampened turnover ratio, I expect to differentiate from momentum clones while improving recent return consistency.

## Insights used
- [mechanism_innovation][beneficial][medium]
- [risk_management][fragile][high]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced momentum-based signal with a Liquidity-Microstructure Interaction metric using Corwin-Schultz spread estimation.** — Moving away from crowded momentum styles towards microstructure-based liquidity frictions provides a structural reason for alpha persistence. Corwin-Schultz spreads identify names where market maker demand is highest, serving as a robust signal for liquidity-driven price discovery.
2. **Added volatility-based signal dampening using a rolling 10-day Parkinson range.** — Scaling by volatility dampens signal intensity during high-stress regimes, addressing the poor Martin ratio observed in parent models. This mechanism makes the signal more adaptive to market volatility bursts.

