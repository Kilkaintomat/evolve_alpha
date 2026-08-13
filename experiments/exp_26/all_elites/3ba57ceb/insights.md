# Factor `3ba57ceb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`03562906`; explore=`17228ac6`; inspirations=`63e90003`, `67fa6b8b`

## Why this mutation
The mutation introduces a directional macro-sensitivity coefficient using rolling correlation with USDRUB to replace the variance-based gate, improving regime adaptation. It also refines the volatility dampener by replacing the rigid exponent with a smoother, dynamically scaled Parkinson range metric to improve signal capacity and reduce turnover.

## Insights used
- [strategy_mutation][beneficial][high]: High signal turnover (128.7) and low autocorrelation (0.55) indicate excessive churning. Shift weights from short-term gap/reversion signals toward the 180-day trend component to stabilize ranking.
- [mechanism_expansion][beneficial][high]: The macro_gate (USDRUB variance) is a novel mechanism but currently uses standard deviation of trend. Replace with a directional macro-sensitivity coefficient (e.g., correlation to USDRUB returns).
- [parameter_optimization][rigid][medium]: The vol_gate exponent 0.85 is a rigid magic number. Parameterize or test 1.0 (linear) vs 0.5 (square root) to better dampen high-volatility regimes without over-suppressing signals.

## Concrete changes from the parent
1. **Implemented a directional macro-sensitivity gate using rolling correlation with USDRUB returns.** — Replacing static variance gates with directional sensitivity allows the factor to align with macro-regime trends, improving the robustness of the beta-residual signal.
2. **Replaced the exponential Parkinson volatility dampener with a linear, adaptive rank-based gate.** — Linear scaling reduces the risk of over-suppressing signals during transitions in volatility and prevents rigid parameter tuning, leading to higher signal capacity.

