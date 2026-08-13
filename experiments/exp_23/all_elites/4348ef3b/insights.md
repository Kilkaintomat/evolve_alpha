# Factor `4348ef3b` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`d01b05a3`; explore=`f2d19a4d`; inspirations=`653ae519`, `7e5e033c`

## Why this mutation
I am addressing high turnover and inconsistent performance by replacing the aggressive VWAP-divergence mechanism with a volume-conditioned reversal and slowing down the composite signal with longer-period smoothing. This hybrid approach preserves the effective Parkinson volatility term-structure filter while enforcing a more stable macro-cross-section interaction, aiming to improve RankICIR and reduce costly churn.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced aggressive VWAP divergence with a volume-weighted reversal factor: (close/vwap - 1) * (volume/ADV).** — This targets microstructure friction more precisely than unweighted divergence, reducing noise-driven churn while keeping institutional-flow signals active.
2. **Replaced simple 60-day EMA smoothing with a 120-day DECAYLINEAR for the final signal composite.** — The high turnover regularizer (0.437) needs mitigation; longer decay windows favor persistent alpha and lower execution costs, common in successful low-churn strategies.
3. **Integrated a non-linear regime filter by applying a clipped sign-consistency threshold to macro-beta.** — Mitigates the negative martin_recency by ensuring the macro-tilt only activates when correlations are sign-consistent, reducing exposure to regime-shift volatility.

