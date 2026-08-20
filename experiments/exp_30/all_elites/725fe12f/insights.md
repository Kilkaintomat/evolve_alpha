# Factor `725fe12f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`46a6932f`; explore=`39b8ab94`; inspirations=`51d9f814`, `96233962`

## Why this mutation
I am combining the microstructure divergence mechanism from the second parent with the robust smoothing approach suggested by the recent lineage insights. By increasing the EMA window to 60 and incorporating a beta-residualized return component, I aim to dampen the excessive turnover observed in the previous generation while retaining the predictive power of VWAP divergence.

## Insights used
- turnover_reduction
- mechanism_expansion
- residual_adjustment

## Concrete changes from the parent
1. **Increased EMA smoothing window from 10 to 60 bars to reduce signal churn and associated turnover penalties.** — High turnover was identified as the primary fitness killer in the lineage; a 60-bar window aligns with the liquidity decay profile and forces the model toward more persistent, lower-turnover signals.
2. **Incorporated beta-residualization on returns using REGBETA to isolate idiosyncratic alpha.** — Residualizing against the market return filters out index-driven noise, improving the signal's information content (RankIC) which was previously diluted by market-correlated volatility.

