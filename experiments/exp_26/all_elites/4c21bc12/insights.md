# Factor `4c21bc12` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5200a996`; explore=`78946d69`; inspirations=`3a45e369`, `b15fd766`

## Why this mutation
This mutation addresses high turnover and low RankIC by integrating an Amihud-style illiquidity proxy and normalizing the signal with abnormal volume, which shifts the strategy from simple momentum towards microstructure-sensitive price discovery. The inclusion of overnight gap information effectively diversifies the alpha signal, directly tackling the performance consistency issues identified in previous generations.

## Insights used
- turnover_optimization
- mechanism_design
- strategy_innovation

## Concrete changes from the parent
1. **Integrated microstructure illiquidity and abnormal volume as signal filters.** — By weighting momentum by Amihud illiquidity and abnormal volume, the program focuses on assets where trading volume contains more information, which should improve the cross-sectional RankIC.
2. **Incorporated an overnight gap component.** — Separating the overnight return from intraday momentum exploits microstructure patterns that are less prone to the high-turnover churn of close-to-close momentum strategies.

