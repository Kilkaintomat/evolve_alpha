# Factor `b3fe5dcb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`57160801`; explore=`88afc093`; inspirations=`cf3b6caa`, `e01d99ff`

## Why this mutation
I am replacing the low-IC Amihud interaction with a price-volume discrepancy metric to capture intraday microstructure friction more effectively. This incorporates a momentum-reversal filter to address the identified policy bias and improve signal-to-noise ratio while keeping turnover low.

## Insights used
- [strategy_mutation][harmful][high]
- [parameter_tuning][rigid][medium]
- [policy_bias][beneficial][medium]

## Concrete changes from the parent
1. **Replaced the static Amihud liquidity measure with a dynamic price-volume discrepancy signal using a 20-bar rolling window.** — The 60-bar window was too slow for MOEX microstructure, leading to high autocorrelation and low IC; shortening to 20 bars improves responsiveness to transient liquidity shocks.
2. **Added an intraday momentum-reversal filter based on the relationship between price change and volume flow.** — This addresses the policy bias by filtering out stocks in persistent bearish traps, ensuring the factor captures mean-reversion only when volume supports the price exhaustion signal.

