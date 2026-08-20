# Factor `3ff8618a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bd6c82fe`; explore=`4613c4ce`; inspirations=`daebda2b`, `c49d9ad1`

## Why this mutation
To address the momentum-clone niche crowding and improve Martin_recency, I shift the mechanism from simple momentum to a liquidity-conditioned overnight gap strategy. This incorporates volume-price divergence to filter the overnight signal and uses a shorter, non-linear decay to maintain responsiveness while managing turnover.

## Insights used
- niche_crowding
- mechanism_expansion
- policy_bias_optimization
- changes.description
- changes.explanation

## Concrete changes from the parent
1. **Incorporated volume-price divergence as a filter for the overnight gap signal; specifically using volume / 60-day mean to weight the gap.** — Adding volume conditioning helps distinguish between noise-driven gaps and liquidity-backed sentiment shifts, which addresses the lack of volume dynamics in the previous momentum-heavy strategy.
2. **Replaced the fixed 150-day DECAYLINEAR with a adaptive dual-window approach (short-term smoothing + signal decay); specifically using a combination of 10-day EMA and 40-day decay.** — The original 150-day window was too rigid and contributed to high autocorrelation; a shorter, multi-stage smoothing approach improves sensitivity to market shifts while maintaining enough stability to lower turnover costs.

