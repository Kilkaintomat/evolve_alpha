# Factor `a85ce7a7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f7f7e417`; explore=`387ab1af`; inspirations=`9739acdd`, `86ac84e8`

## Why this mutation
I synthesized the robust volatility-momentum logic of Parent 1 with the liquidity-sensitive pricing mechanism (VWAP deviation) suggested by the insights. This approach targets higher efficiency by reducing turnover via DECAYLINEAR, addressing the high signal density identified in Parent 2.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Implemented a liquidity-aware momentum factor using VWAP-to-close deviation scaled by return-sign volatility.** — Incorporating VWAP provides a volume-weighted reference point superior to simple close-to-close returns, and weighting it by volatility-regime filters (from the parent's logic) helps in dampening signals during high-noise, high-drawdown regimes.
2. **Applied DECAYLINEAR to smooth the factor output.** — This reduces the signal turnover and mitigates the turnover regularizer penalty, which was identified as a drag on fitness in Parent 2.

