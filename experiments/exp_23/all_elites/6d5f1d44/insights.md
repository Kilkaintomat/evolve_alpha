# Factor `6d5f1d44` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7d7e9a87`; explore=`e89144fa`; inspirations=`511177cb`, `82b0e68f`

## Why this mutation
The current mechanism is suffering from high signal churn and lack of macro-conditional robustness. By combining microstructure VWAP-pressure with a macro-trend filter (Brent/USDRUB) and volatility-scaling, we improve signal quality and consistency while reducing reliance on raw momentum.

## Insights used
- The factor is a slow-moving directional count (autocorr 0.98). Replace the raw directional count with a turnover-weighted version or volume-price interaction to improve responsiveness and reduce style correlation.
- The factor shows high MDD (0.51) and negative recent performance. Introduce a volatility-scaling term (e.g., divide by TS_STD of returns) to dampen signals in high-volatility regimes.
- Introduce a macro-conditional trigger using 'brent' or 'usdrub' changes as a multiplier. Conditioning the directional bias on macro trends can improve factor robustness across regimes.

## Concrete changes from the parent
1. **Integrated a macro-conditional multiplier and volatility-based signal dampening.** — Conditioning the factor on the 20-day trend of macro indicators (Brent/USDRUB) aligns the strategy with broader market regimes, while dividing by rolling return volatility scales down participation in high-risk regimes, directly addressing the observed high MDD.
2. **Refined the VWAP pressure mechanism using volume-weighted liquidity normalization.** — Replacing raw price-based components with liquidity-adjusted VWAP pressure shifts the mechanism towards microstructure flow, reducing correlation with standard momentum anchors.

