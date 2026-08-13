# Factor `2332149d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3fedaf29`; explore=`b641fbef`; inspirations=`3c92e39f`, `73ecfa1e`

## Why this mutation
Used a hybrid approach by combining the microstructure-liquidity intuition from the high-turnover parent with a broader macro-regime gating mechanism to stabilize performance. The new regime-gate uses a tanh-scaled USDRUB trend to modulate the signal instead of binary switches, reducing noise while capturing regime conviction.

## Insights used
- strategy_mutation
- mechanism_expansion
- policy_bias_tuning

## Concrete changes from the parent
1. **Replaced binary regime-switching with a continuous tanh-based scaling factor derived from the USDRUB trend.** — Binary gates create unstable discontinuities in the signal. A tanh mapping provides a smooth, differentiable regime multiplier that prevents signal flipping at trend thresholds, improving t-stat consistency.
2. **Integrated an Amihud-style liquidity proxy (turnover/volatility) as a conditioning weight for the alpha components.** — Conditioning momentum and microstructure alpha on local liquidity helps ignore signals generated in low-liquidity, high-noise environments, reducing the effective turnover regularizer by suppressing noisy entries.

