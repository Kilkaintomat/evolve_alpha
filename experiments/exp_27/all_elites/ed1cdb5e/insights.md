# Factor `ed1cdb5e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8d485223`; explore=`b5e442a2`; inspirations=`82c0bb36`, `5435b286`

## Why this mutation
I am introducing a refined microstructure-based liquidity signal (Amihud-style) and strengthening the overnight gap capture through trend conditioning to improve the Martin Ratio and reduce reliance on momentum-style signals.

## Insights used
- [mechanism_expansion][beneficial][high]
- [policy_bias][beneficial][medium]
- [strategy_mutation][fragile][medium]

## Concrete changes from the parent
1. **Integrated an Amihud-style illiquidity proxy using daily value and absolute return to improve microstructure-driven signal differentiation.** — Adding a liquidity-based anomaly helps diversify the factor away from pure price-momentum signals, which lowers style correlation and provides a more robust mechanism for cross-sectional ranking.
2. **Conditioned the overnight gap signal using a 20-day trend of USDRUB to capture macro-regime sensitivity.** — Gap behavior is often state-dependent; conditioning by a macro trend allows the factor to adapt its sign based on the broader risk environment, improving signal reliability.
3. **Transitioned from a pure additive composite to a liquidity-gated structure by scaling signals with a 60-bar EMA of volume relative to historical averages.** — Replacing a rigid relative rank with an EMA-based liquidity gate reduces noise in the signal construction while maintaining the responsiveness required to manage turnover costs.

