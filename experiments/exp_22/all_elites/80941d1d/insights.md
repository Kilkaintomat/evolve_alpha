# Factor `80941d1d` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`8c3a7f3d`; explore=`22a1711b`; inspirations=`06d3619c`, `c91332cb`

## Why this mutation
I am hybridizing the momentum-macro mechanism with a liquidity-conditioned microstructure signal to fix excessive turnover while retaining regime-awareness. By replacing the binary macro-mask with a continuous regime trend and incorporating a Parkinson-range-based volatility denominator, I aim to smooth signal transitions and improve tail-risk management.

## Insights used
- [turnover_optimization]
- [parameter_optimization]
- [new_mechanism]

## Concrete changes from the parent
1. **Increased the signal smoothing decay window from 10 to 30 bars and removed the hard binary macro-regime mask in favor of a continuous trend multiplier.** — High turnover was identified as the primary fitness killer. Increasing the smoothing horizon reduces churn, while transitioning from a binary mask to a continuous multiplier prevents abrupt rank-score shifts.
2. **Replaced the standard deviation volatility normalization with a Parkinson-range-based (High/Low) volatility denominator.** — Parkinson range is a more robust indicator of intraday liquidity stress than standard deviation. Using it as a signal denominator helps dampen volatility in regimes where price swings are noisy rather than directional.

