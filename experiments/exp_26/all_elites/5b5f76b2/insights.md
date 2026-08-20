# Factor `5b5f76b2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3560185a`; explore=`7d10c2f1`; inspirations=`7f4d7f07`, `82485644`

## Why this mutation
The signal structure is optimized by replacing the high-turnover EMA-based momentum with a volatility-adjusted, decay-smoothed microstructure reversal. This balances the need for alpha responsiveness with turnover control to stabilize the B2 book performance.

## Insights used
- turnover_optimization
- mechanism_design
- liquidity_gate

## Concrete changes from the parent
1. **Replaced high-turnover EMA-based momentum with a volatility-normalized reversal factor.** — High turnover (233.2) was identified as a major fitness drag; using a vol-normalized reversal component (close/vwap - 1) smoothed by DECAYLINEAR reduces unnecessary churn while maintaining signal quality.
2. **Implemented a relative turnover-liquidity gate to scale signal confidence.** — Normalizing the signal by rolling average volume (adv20) ensures that price moves in low-liquidity environments are filtered, preventing the strategy from chasing noisy, low-conviction price action.

