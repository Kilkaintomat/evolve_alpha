# Factor `666b7b94` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a4016a68`; explore=`95bbed5a`; inspirations=`154f88b9`, `9dd4cdee`

## Why this mutation
Combining Parent 1's momentum stability with Parent 2's gap-reversal logic, we replace the rigid 12-bar trend with a volume-weighted decay mechanism and introduce macro-regime conditioning. This approach directly addresses the high turnover of the gap-reversal component while differentiating the factor from pure price-momentum clones.

## Insights used
- [mechanism_expansion][beneficial][high]
- [strategy_mutation][fragile][medium]
- [turnover_reduction][harmful][high]

## Concrete changes from the parent
1. **Integration of volume-weighted relative price momentum with a decay-linear smoothing operator.** — This replaces the simple price-based trend with a volume-aware signal, addressing price-momentum cloning while providing a more robust mechanism to capture institutional flow.
2. **Application of a macro-conditioned regime multiplier (USDRUB) to the signal.** — Injecting external macro-context forces the factor to exhibit regime-switching behavior, which is structurally more persistent and less prone to overfitting than pure time-series price signals.
3. **Smoothing output with DECAYLINEAR to lower rank-autocorrelation churn.** — The high turnover regularizer in the parent models is mitigated by applying a temporal smoothing decay to the ranking input, balancing signal responsiveness with execution cost.

