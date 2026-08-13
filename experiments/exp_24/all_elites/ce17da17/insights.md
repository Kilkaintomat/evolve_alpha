# Factor `ce17da17` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3e9ffc0c`; explore=`40e667ca`; inspirations=`9058fe78`, `a4b538c2`

## Why this mutation
The current signal suffers from high turnover and noise. I have introduced a more stable liquidity-filtered structural alpha by combining idiosyncratic returns with an Amihud-based filter, while increasing the smoothing windows to force a lower-turnover, longer-horizon signal.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_expansion][beneficial][high]
- [threshold_tuning][rigid][medium]

## Concrete changes from the parent
1. **Increased signal smoothing lookbacks to 500 and 250 bars.** — Extending the decay horizon is necessary to dampen high-frequency noise and meet the <10x turnover constraint, which is currently penalizing the factor's fitness.
2. **Introduced Amihud-based liquidity filter.** — Refining the investable pool with a liquidity metric helps avoid microstructure noise, improving the quality of the long-only ranking.
3. **Replaced volatile Parkinson volatility denominator with a 60-bar EMA.** — Using a robust EMA-based volatility measure prevents extreme signal values in high-volatility regimes and stabilizes the alpha component.

