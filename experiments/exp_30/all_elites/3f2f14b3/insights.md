# Factor `3f2f14b3` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`cf3b6caa`; explore=`3439c8da`; inspirations=`88afc093`, `6fdaac26`

## Why this mutation
I am combining the microstructure-based VWAP divergence with a liquidity-conditioned scaling factor (Amihud) to reduce signal turnover and improve cross-sectional separation. This hybrid approach addresses the high turnover penalty observed in the parent while leveraging the institutional execution signal.

## Insights used
- strategy_mutation [harmful] [high]
- mechanism_design [beneficial] [medium]
- strategy_mutation [beneficial] [medium]

## Concrete changes from the parent
1. **Integrated an Amihud liquidity filter to scale the VWAP-divergence signal.** — Scaling by the inverse of the Amihud illiquidity measure rewards signals in more liquid regimes where execution is reliable, while reducing the impact of noisy, low-liquidity bars that often create high signal churn.
2. **Replaced the 20-bar EMA with a 60-bar DECAYLINEAR smoothing.** — Longer-term smoothing with linear decay provides a more robust, persistent signal than simple EMA, significantly reducing rank autocorrelation and turnover regularizer penalties.

