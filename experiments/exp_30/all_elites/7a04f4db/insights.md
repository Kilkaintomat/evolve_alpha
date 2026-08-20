# Factor `7a04f4db` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cf3b6caa`; explore=`57160801`; inspirations=`88afc093`, `e01d99ff`

## Why this mutation
The current microstructure-based reversal mechanism is effective but too noisy, resulting in high signal turnover. I am introducing a liquidity-conditioned weight (Amihud-style) to dampen signals during illiquid periods and extending the smoothing window to improve signal persistence and reduce execution churn.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_diversification][rigid][medium]

## Concrete changes from the parent
1. **Introduced liquidity-weighting using a rolling median turnover ratio to dampen reversal signals during low-liquidity regimes.** — Liquidity-driven price impact is higher in illiquid names; scaling reversal intensity by turnover helps avoid spurious signals in names where price discovery is thin.
2. **Extended the smoothing window from 20 to 60 bars using a linear decay mechanism.** — Short-term EMAs (20-bar) were too reactive, causing high turnover and commission leakage; a 60-bar linear decay provides a longer information horizon to survive the T+1 execution lag.

