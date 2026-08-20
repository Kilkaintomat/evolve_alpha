# Factor `d005baa9` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`d54947c2`; explore=`b877c6b3`; inspirations=`dfab20f2`, `119e8ec4`

## Why this mutation
I am adopting a hybrid strategy: preserving the effective VWAP-gap mechanism while applying targeted refinements to improve turnover and volatility adjustment. By increasing the smoothing window and incorporating volatility-based scaling, I aim to lower turnover costs and improve the risk-adjusted return (Sharpe/Calmar) while maintaining the idiosyncratic signal strength.

## Insights used
- turnover_optimization
- policy_bias
- style_diversification

## Concrete changes from the parent
1. **Increased the EMA smoothing window from 40 to 80 days and transitioned signal scaling to a volatility-adjusted framework.** — Increasing the smoothing window (EMA span) directly addresses the high turnover observed in the parent (54.7 annual), as requested by the turnover_optimization insight. Dividing by TS_STD provides the volatility-adjustment requested by policy_bias to dampen signals during turbulent regimes and improve consistency.
2. **Introduced SIGNEDPOWER non-linear transformation to the final raw signal.** — Applying a non-linear power transform helps differentiate the signal from linear momentum and reversal styles (style_diversification), potentially reducing style_max_corr and allowing the factor to find a more unique niche in the library.

