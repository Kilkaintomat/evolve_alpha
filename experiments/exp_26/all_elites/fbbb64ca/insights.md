# Factor `fbbb64ca` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`93e50340`; explore=`19095e48`; inspirations=`776b9f9d`, `608f768d`

## Why this mutation
The previous mechanism suffered from over-smoothing and ineffective macro-tilts. By introducing a tighter, microstructure-focused signal (VWAP divergence) combined with a more responsive decay filter and non-linear volatility normalization, we aim to improve both the information decay horizon and consistency.

## Insights used
- turnover_optimization
- volatility_scaling
- microstructure_expansion

## Concrete changes from the parent
1. **Replaced the 60-day DECAYLINEAR with a more adaptive 30-day EMA to balance signal reactivity and turnover.** — The 60-day smoothing was too sluggish, causing the signal to lose predictive power (lowering IC). A 30-day EMA provides a better trade-off between capturing intraday microstructure shifts and maintaining low rank turnover.
2. **Introduced a VWAP divergence term (Close/VWAP - 1) and replaced the additive USDRUB trend with a sigmoid-scaled volatility normalization.** — VWAP divergence captures intraday execution pressure better than simple returns, while tanh/sigmoid scaling avoids the noise amplification seen in the previous inverse-volatility denominator.

