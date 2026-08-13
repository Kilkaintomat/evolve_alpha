# Factor `cd4c1b68` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3328e2e6`; explore=`160bad77`; inspirations=`62a17803`, `54799c27`

## Why this mutation
The current factor suffers from extreme persistence (autocorr=0.999) which limits responsiveness to market shifts. By introducing a gap-based component and reducing the smoothing window, we increase signal freshness while maintaining structural robustness through liquidity and macro-regime filtering.

## Insights used
- [strategy_mutation][beneficial][high]: The factor ignores intraday gaps. Incorporate the difference between OPEN and previous CLOSE to capture overnight information, which is a distinct mechanism from current microstructure friction.
- [policy_bias_optimization][rigid][medium]: The 120-day DECAYLINEAR smoothing is highly aggressive for turnover reduction but limits signal freshness. Reduce the window towards 40-60 bars to match the observed decay horizon.

## Concrete changes from the parent
1. **Incorporated an overnight gap signal (Open/Previous Close) to capture structural reversal potential.** — Overnight price action often contains distinct information from intraday microstructure noise; adding this component diversifies the signal source beyond just liquidity and macro-beta.
2. **Reduced DECAYLINEAR smoothing window from 120 bars to 60 bars.** — The previous 120-bar window was overly restrictive, leading to an autocorrelation near 1.0; a 60-bar window better balances signal freshness with the turnover regularizer constraints.

