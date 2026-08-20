# Factor `e23d082d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`559c4d6e`; explore=`62ab01e9`; inspirations=`72be62d8`, `4a4408bd`

## Why this mutation
I am introducing a volatility-regime toggle using Parkinson Range to better capture market uncertainty, combined with a liquidity-adjusted reversal signal to address the low RankIC issues noted in the lineage. By refining the signal with a non-linear interaction and adjusting the smoothing window, I aim to balance persistence with responsiveness to survive execution costs.

## Insights used
- [turnover_optimization]
- [mechanism_diversification]
- [logic_mutation]

## Concrete changes from the parent
1. **Replaced simple return-mean-reversion with a Parkinson-Range-scaled liquidity-adjusted reversal.** — Parkinson Range (high/low) better captures intraday volatility and risk premia than simple returns, increasing the robustness of the signal against regime shifts. This helps differentiate the factor from simple momentum-based clones.
2. **Added a volatility-regime toggle to scale the factor components dynamically.** — Scaling by rolling market volatility allows the factor to dampen its signal during high-volatility, low-information regimes, preventing the signal from churning needlessly during market-wide stress.

