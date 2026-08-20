# Factor `9b364f3d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`407b1085`; explore=`e9350316`; inspirations=`1870ab1e`, `ff8096b7`

## Why this mutation
I am introducing a non-linear lead-lag mechanism by incorporating a RUONIA-relative interest rate sensitivity term and enhancing the liquidity-divergence signal with a SIGNEDPOWER transformation. These changes target the identified weaknesses in martin_recency and style-crowding by moving beyond simple linear momentum components towards structural micro-structure sensitivities.

## Insights used
- martin_recency fragility high
- liquidity_logic beneficial medium
- macro_conditioning beneficial low

## Concrete changes from the parent
1. **Integrated RUONIA-based interest rate sensitivity by calculating the 20-day trend of the RUONIA rate as a proxy for structural macro-risk.** — Interest rate sensitivity is a key MOEX driver; this captures structural macro-pressure that standard momentum metrics miss, helping to diversify the style profile.
2. **Applied SIGNEDPOWER(..., 0.5) to the Amihud liquidity-divergence signal to create a non-linear activation for extreme liquidity shocks.** — Extreme liquidity shocks often have non-linear impacts on price reversals; adding this transformation enhances the factor's sensitivity to these tail events.

