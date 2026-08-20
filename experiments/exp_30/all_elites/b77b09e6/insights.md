# Factor `b77b09e6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3d70a220`; explore=`dc22626e`; inspirations=`88a25a35`, `c175950c`

## Why this mutation
I am replacing the rigid EMA smoothing with a faster decay profile and incorporating Parkinson volatility to down-weight noise during high-volatility regimes, addressing high signal turnover while improving idiosyncratic alpha capture. This hybrid approach preserves the effective beta-residual momentum mechanism while introducing structural microstructure conditioning.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [strategy_mutation]

## Concrete changes from the parent
1. **Reduced smoothing window and replaced EMA with a faster decay to improve information recency; specifically changed EMA(20) to DECAYLINEAR(10).** — High signal turnover (185+) and stale signals were driving down fitness; faster decay improves responsiveness to market-residual forward returns.
2. **Introduced Parkinson volatility scaling to condition the reversal signal; used high/low price range as a volatility proxy.** — Reversal signals are often noisy during high-volatility regimes; normalizing by the Parkinson range helps down-weight unreliable signals.

