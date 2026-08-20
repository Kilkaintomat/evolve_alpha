# Factor `64a9f372` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bb5947ca`; explore=`148727d0`; inspirations=`49183919`, `54bf0de9`

## Why this mutation
I am introducing a regime-dependent signal that combines a long-term momentum trend with an overnight gap-liquidity filter. This mechanism mitigates the high style correlation of previous iterations while leveraging the beneficial overnight gap signal only under high-volume conviction.

## Insights used
- [style_diversification][harmful][high]
- [signal_mechanics][beneficial][medium]
- [signal_components][beneficial][medium]

## Concrete changes from the parent
1. **Implemented a volume-conditioned overnight gap signal.** — By filtering the overnight gap component with relative volume, I reduce noise and capture information diffusion only when market conviction is high, improving RankIC robustness.
2. **Introduced an asymmetric volatility scaler using down-moves only.** — Replacing symmetric Parkinson volatility with asymmetric down-move volatility better captures tail risk, aligning with the beneficial insight regarding improved tail-risk ranking.

