# Factor `148727d0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ca8c4f17`; explore=`7925c5fd`; inspirations=`5c6554cc`, `6e8c30be`

## Why this mutation
The current factor suffers from high autocorrelation and signal lag due to the 20-bar DECAYLINEAR window and reliance on simple trend slopes. I introduced a 5-day reversal component to capture short-term microstructure mean reversion and replaced the static spread with a ZSCORE-bounded liquidity proxy to enhance signal quality and stability.

## Insights used
- strategy_mutation[beneficial][high]
- parameter_tuning[beneficial][medium]
- strategy_mutation[fragile][low]

## Concrete changes from the parent
1. **Integrated a short-term 5-day return reversal component, negatively ranked to exploit mean reversion.** — MOEX liquid stocks exhibit mean-reverting behavior over short horizons; adding this component counterbalances the momentum signal and improves responsiveness.
2. **Refined liquidity adjustment by replacing raw spread with ZSCORE(1 / (spread + 1e-9)).** — This bounds the influence of outlier transaction costs and prevents the signal from being dominated by illiquid or high-spread names.
3. **Reduced DECAYLINEAR window from 20 to 10 bars.** — Aligns the signal decay with the 16.4-bar information horizon to reduce lag and improve responsiveness to recent market regime changes.

