# Factor `0d629524` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`7dd1a8e7`; explore=`f8689dbe`; inspirations=`838a6b72`, `4226df26`

## Why this mutation
I am introducing a 'Gap-Reversal' mechanism to capture overnight information leakage while utilizing a smoother, tanh-based liquidity scaling to replace the rigid binary filter. This approach addresses style crowding while improving coverage and risk consistency, directly responding to the identified fragility in Martin recency and style correlation.

## Insights used
- [strategy_mutation][fragile][high]
- [policy_bias][rigid][low]
- [new_mechanism][beneficial][high]

## Concrete changes from the parent
1. **Integrated an overnight gap-reversal signal calculated as the log return of (open / prev_close).** — Overnight information leakage is distinct from the residual-momentum core; this mechanism diversifies the alpha source and directly targets the style-crowding issue by reducing reliance on 360-day momentum.
2. **Replaced the binary liquidity filter with a tanh-based continuous liquidity scaling.** — Binary gates create rigid turnover spikes; a smooth tanh function allows for more gradual position sizing based on liquidity, increasing coverage and reducing the turnover penalty.

