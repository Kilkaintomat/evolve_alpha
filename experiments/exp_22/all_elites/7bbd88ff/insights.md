# Factor `7bbd88ff` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4d17db06`; explore=`043ec230`; inspirations=`ba7499e5`, `7dfe21b1`

## Why this mutation
Stabilized signal turnover by increasing the decay window to reduce churn while incorporating USDRUB/Brent volatility-correlation to create a dynamic regime switch. This replaces the static tanh macro-tilt to improve performance consistency across volatile regimes.

## Insights used
- [turnover_optimization][harmful][high]
- [strategy_mutation][fragile][high]
- [volatility_mechanism][fragile][medium]

## Concrete changes from the parent
1. **Increased DECAYLINEAR smoothing window from 12 to 24 bars.** — High turnover was identified as a primary fitness drag; increasing the decay window enforces persistence and reduces transaction cost-related turnover regularizer penalties.
2. **Replaced static tanh USDRUB regime with a volatility-correlation filter using 60-day rolling correlation of USDRUB and Brent changes.** — Static regime indicators often fail to generalize. A correlation-based indicator captures the relationship between FX and Commodities prevalent in the MOEX, improving regime-switching robustness.
3. **Applied volatility dampener exclusively to the trend component while leaving the gap anomaly unscaled.** — Dampening the entire signal reduces alpha intensity in high-volatility regimes. Isolating the trend component preserves the responsiveness of the gap-reversal signal during periods of market stress.

