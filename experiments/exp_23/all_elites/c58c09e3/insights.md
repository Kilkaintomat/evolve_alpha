# Factor `c58c09e3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`710e4425`; explore=`f5630865`; inspirations=`ed4f1acf`, `d5711b54`

## Why this mutation
The existing strategy is a momentum-heavy momentum clone (style_max_corr=0.862) with high turnover. I have replaced the rigid 360-day momentum window with an adaptive, liquidity-shock oriented mechanism and introduced an Amihud-based microstructure component to diversify away from pure price-momentum and improve signal persistence.

## Insights used
- [strategy_mutation][beneficial][high]
- [style_diversification][harmful][high]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Replaced the rigid 360-day residual momentum component with a dual-window Amihud-shock mechanism.** — Moving from pure price-trend momentum to liquidity-shock microstructure captures institutional friction instead of just price persistence, which reduces the style correlation with canonical momentum.
2. **Introduced a sigmoidal rank-based liquidity filter.** — Replacing binary or linear filters with a logistic transformation stabilizes the signal cross-section and reduces churn in low-liquidity regimes, directly addressing the high turnover regularizer.

