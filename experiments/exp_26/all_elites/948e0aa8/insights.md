# Factor `948e0aa8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`081dcb19`; explore=`2a91a6ad`; inspirations=`55bc28fd`, `7235714f`

## Why this mutation
The current signal suffers from high turnover and inconsistent performance (low martin_recency). By introducing a liquidity-adjusted turnover shock and extending the decay window, we aim to penalize noisy signals and prioritize consistent, trend-following behavior that persists beyond microstructure noise.

## Insights used
- [turnover_optimization]
- [mechanism_discovery]
- [strategy_mutation]

## Concrete changes from the parent
1. **Integrated a liquidity-adjusted turnover shock to normalize liquidity regimes and penalize extreme fluctuations.** — Normalizing turnover to regime-relative shocks helps differentiate between genuine institutional conviction and noisy high-turnover spikes, improving the signal-to-noise ratio.
2. **Extended the DECAYLINEAR signal smoothing window from 60 to 180 bars.** — Lengthening the decay duration forces the signal to capture slower, more persistent trends, directly reducing the signal turnover regularizer penalty and improving overall consistency.
3. **Replaced linear Parkinson volatility scaling with a non-linear threshold-based gating mechanism.** — A non-linear gate treats high-volatility regimes more aggressively, reducing position size when the underlying price action is unstable, thereby improving risk-adjusted returns.

