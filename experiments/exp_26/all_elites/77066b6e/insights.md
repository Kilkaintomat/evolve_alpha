# Factor `77066b6e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`45637f83`; explore=`38133570`; inspirations=`bee5edcc`, `a1ef608a`

## Why this mutation
I am combining the volume-weighted return trend with a new liquidity-adjusted microstructure reversal mechanism to improve signal quality and consistency. By incorporating a longer-term liquidity filter and stabilizing the beta-neutralization, I expect to reduce signal turnover while maintaining the high IC-tstat observed in successful variants.

## Insights used
- turnover_reduction
- mechanism_design
- new_mechanism

## Concrete changes from the parent
1. **Implemented a dual-layer signal synthesis combining volume-weighted momentum with a liquidity-aware gap-reversal term.** — This structure balances the persistence of institutional conviction (momentum) with short-term microstructure mean-reversion (gap-mismatch), which provides a more robust signal than either component alone.
2. **Expanded the beta-neutralization estimation window from 20 to 65 days and replaced the simple turnover filter with a volatility-weighted liqudity penalty.** — Increasing the estimation window for beta provides a more structural (less noisy) estimate of market risk, while the volatility-weighted liquidity penalty ensures we do not chase signals in stocks whose liquidity is currently being disrupted by high volatility.

