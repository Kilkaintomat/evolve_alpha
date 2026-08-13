# Factor `37491532` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2814cd65`; explore=`d22adfcc`; inspirations=`b6a2e682`, `bdac6a4c`

## Why this mutation
The model incorporates an Amihud-based reversal mechanism to capture liquidity-driven microstructure anomalies while adjusting decay parameters to reduce turnover-related fitness decay. By scaling idiosyncratic returns instead of ranking them prematurely, we preserve cross-sectional signal intensity, addressing the identified policy bias.

## Insights used
- turnover_tuning
- mechanism_expansion
- policy_bias

## Concrete changes from the parent
1. **Integrated an Amihud liquidity-based reversal component (abs(ret)/value) as a microstructure filter.** — This captures price-impact anomalies unique to the MOEX environment, diversifying the alpha beyond simple momentum and trend signals.
2. **Increased decay windows to (120, 252) and adjusted signal synthesis to preserve raw idiosyncratic return scales.** — Increasing decay reduces high-frequency noise and churn, while preserving raw return scale ensures that high-alpha names are not flattened by premature cross-sectional ranking.

