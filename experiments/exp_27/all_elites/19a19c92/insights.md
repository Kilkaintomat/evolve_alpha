# Factor `19a19c92` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e8386fe8`; explore=`598c0f6a`; inspirations=`4dae2173`, `cd6c843f`

## Why this mutation
I am shifting the mechanism from a high-turnover residual-momentum variant to a structural microstructure model based on volume-price divergence, which is less saturated. By replacing the noisy EMA-based residual return with a volatility-weighted volume-price flow, I expect to lower the style correlation and improve rank consistency.

## Insights used
- [style_convergence]
- [mechanism_redevelopment]
- [fitness_bottleneck]

## Concrete changes from the parent
1. **Replaced the EMAd residual-return signal with a volume-price divergence mechanism, specifically using the correlation between daily returns and daily volume.** — Residual-momentum signals are saturated and high-turnover; moving to a volume-price flow mechanism targets a different microstructure effect that is generally more orthogonal to style anchors.
2. **Introduced a volatility-scaled turnover-weighted flow instead of simple residual return.** — Weighting by volatility (Parkinson) and liquidity-flow (volume) stabilizes the signal against regime shifts, which should improve the sign consistency of the IC and address the negative fitness_core.

