# Factor `e5e9106d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`60eaaf9c`; explore=`51d455c9`; inspirations=`d762a51a`, `4f3dfe47`

## Why this mutation
The existing factor is too reliant on slow smoothing (60-day EMA). By introducing a faster 5-day reversal component and refining the microstructure signals with a more adaptive volatility estimator, we can improve signal reactivity while keeping turnover costs controlled.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [information_horizon]

## Concrete changes from the parent
1. **Reduced smoothing window span from 60 to 20 for the final factor aggregation.** — High factor autocorr (0.993) signals excessive persistence that masks alpha. Reducing the EMA span increases reactivity to short-term market changes.
2. **Integrated a 5-day return reversal component into the final signal construction.** — Adding a faster alpha anchor helps capture short-term microstructure mean reversion, addressing the weak information horizon found in the parent.
3. **Replaced the 60-bar static volatility scaling with a volatility-adjusted momentum interaction.** — Static scaling in high-volatility regimes can be brittle. Interaction-based scaling better reflects the risk-adjusted conviction of the signal.

