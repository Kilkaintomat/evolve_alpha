# Factor `d824a586` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9e17db4e`; explore=`79eca52a`; inspirations=`bb5947ca`, `4d17db06`

## Why this mutation
I am integrating a distance-to-high anchor (c / TS_MAX(high, 252)) to improve style diversification, as suggested by insights, while maintaining the proven structural momentum components. I've also implemented a volatility-scaled decay mechanism to balance responsiveness with turnover reduction, addressing the fitness penalty associated with high churn.

## Insights used
- style_diversification
- turnover_optimization
- volatility_scaling

## Concrete changes from the parent
1. **Integrated a long-term 'distance to high' anchor (c / TS_MAX(high, 252)) to capture mean reversion dynamics distinct from momentum.** — This provides a non-momentum style signal that improves the factor's alignment with long-term trends and reduces reliance on pure short-term reversals.
2. **Increased the DECAYLINEAR window to 40 bars and applied volatility-based signal scaling.** — Extending the decay window stabilizes the ranking and reduces turnover penalty, while volatility scaling ensures consistent cross-sectional impact across market regimes.

