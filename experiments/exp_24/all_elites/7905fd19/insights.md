# Factor `7905fd19` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`545eb70b`; explore=`b6f24fdf`; inspirations=`526c8d38`, `5468d356`

## Why this mutation
The current mechanism is style-diverse but lacks alpha-extraction directional edge, evidenced by negative beta-neutral performance. This mutation introduces a robust volatility-scaling mechanism and weights the overnight-gap anomaly more heavily to improve the signal's directional strength.

## Insights used
- strategy_mutation[beneficial][medium]
- policy_bias_optimization[harmful][high]
- new_mechanism[beneficial][high]

## Concrete changes from the parent
1. **Increased the weight of the overnight-gap signal and introduced a non-linear scaling for liquidity filters.** — The overnight gap provides an alpha source decoupled from daytime price-volume trends; weighting it more heavily helps improve the signal's directional edge. Non-linear scaling on liquidity ensures the most liquid names are prioritized, improving execution quality.
2. **Refined Parkinson range volatility scaling with tighter clipping bounds.** — Removing outliers in the volatility denominator reduces noise in the signal scaling, preventing extreme volatility spikes from distorting the ranking.

