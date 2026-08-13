# Factor `fb2aa127` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`ceae14c8`; explore=`a32123a4`; inspirations=`d887e8f7`, `b88f83eb`

## Why this mutation
I am combining microstructure-based VWAP divergence with a dynamic, turnover-reducing decay mechanism to address the high signal churn observed in recent generations. By introducing an adaptive liquidity-based weighting and shortening the decay window, the factor will better capture structural trends while minimizing turnover-related costs.

## Insights used
- [strategy_mutation] (beneficial) (high): The signal decay linear parameter (120) is likely too long for a cross-sectional alpha, causing high turnover (83.2). Reduce to 20-40 to improve IC decay horizon and reduce turnover regularizer penalty.
- [strategy_mutation] (beneficial) (medium): The liquidity weight (vol/EMA(vol,60)) is overly sensitive to outliers. Replace with RANK(vol) / RANK(EMA(vol,60)) to ensure a more uniform distribution of liquidity-based conviction.
- [strategy_mutation] (beneficial) (medium): Overnight gap (O/C-1) and Flow Pressure (C/VWAP-1) are treated as additive. Try multiplying them (signed) to only capture gaps that align with institutional flow pressure.

## Concrete changes from the parent
1. **Reduced signal decay window from 120 to 30 bars and standardized liquidity weighting using RANK operators.** — High turnover was identified as a primary drag on fitness; reducing the decay window aligns the signal with more recent regime drift, and using RANK for liquidity weighting eliminates outlier sensitivities.
2. **Multiplicative interaction of overnight gaps and flow pressure.** — Replacing additive components with a signed product ensures that signals only trigger when both overnight information gaps and intra-day institutional flow pressure are directionally aligned, filtering out noise.

