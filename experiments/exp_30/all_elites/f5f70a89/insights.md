# Factor `f5f70a89` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9cbed0db`; explore=`88a25a35`; inspirations=`3d70a220`, `55bfd973`

## Why this mutation
I am replacing the slow, static momentum signal with a regime-aware, microstructure-focused intraday reversal mechanism. By incorporating volume-price divergence (using VWAP) and an overnight gap reversal conditioned on liquidity, I address the high turnover regularizer and the stale signaling identified in the program insights.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_design][beneficial][high]
- [policy_bias][harmful][medium]

## Concrete changes from the parent
1. **Replaced static price-momentum with a liquidity-conditioned intraday reversal signal.** — Moving from SMA(ret) to a combination of overnight gap reversal and intraday vwap-relative pricing targets faster alpha components that do not rely on slow price trends, directly addressing the stale signal turnover.
2. **Introduced liquidity-aware weighting using ruble turnover.** — Scaling by turnover-based metrics (Amihud-lite) filters out noise in illiquid names, ensuring the factor captures meaningful price discovery rather than liquidity-driven volatility.

