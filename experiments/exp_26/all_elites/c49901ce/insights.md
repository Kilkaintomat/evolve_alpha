# Factor `c49901ce` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`92e952aa`; explore=`98ea55f3`; inspirations=`0e39c4f6`, `a0fe1db4`

## Why this mutation
This evolution synthesizes high-persistence momentum with microstructure-informed liquidity constraints to address the high-turnover failure identified in recent lineage. By replacing the overly reactive EMA(252) with a decay-linear smoothing and incorporating a liquidity-adjusted price-volume divergence, we expect to stabilize signal autocorrelation and improve risk-adjusted returns.

## Insights used
- turnover_reduction
- mechanism_expansion
- recency_improvement

## Concrete changes from the parent
1. **Replaced high-churn EMA with localized DECAYLINEAR persistence and liquidity-adjusted alpha composition.** — High turnover (146.5) and negative Martin ratios suggest the previous EMA-based smoothing was either too slow (latency) or too noisy. DECAYLINEAR provides a more controlled decay profile that preserves recency without the excessive lag of a 252-day EMA.
2. **Integrated Amihud-proxy liquidity weighting to condition the signal strength.** — Amihud-based illiquidity scaling helps focus the rank-based alpha on liquid, institutionally-tradable names, which helps reduce the impact of idiosyncratic microstructure noise in the long-only book.

