# Factor `5146f6d0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8a49ffde`; explore=`90b6f0ab`; inspirations=`77a86814`, `feec0956`

## Why this mutation
The mutation addresses the high-turnover/low-signal-persistence of the original price-based mechanism by introducing volume-based liquidity dynamics and smoothing. By replacing raw price-level differentials with volume-weighted price-VWAP deviations and applying a temporal decay, the factor becomes more stable and better suited for the MOEX environment.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [policy_bias]

## Concrete changes from the parent
1. **Incorporated volume-weighted price deviation from VWAP to replace raw price-range interactions.** — Raw price-based range signals often suffer from high turnover and noise; volume-weighting provides a liquidity-informed filter that identifies price exhaustion or accumulation more reliably.
2. **Applied DECAYLINEAR smoothing to the raw signal composite.** — The original signal had a decay horizon of 1.0, causing prohibitive transaction costs. Temporal smoothing ensures signal persistence over multiple bars, reducing churn as suggested by turnover optimization insights.
3. **Introduced abnormal volume as a conditioning factor for price momentum.** — Conditioning price momentum on abnormal volume helps filter out noise-driven price moves, focusing capital on trends supported by institutional liquidity.

