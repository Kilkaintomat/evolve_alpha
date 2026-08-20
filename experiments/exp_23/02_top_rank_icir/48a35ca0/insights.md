# Factor `48a35ca0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`59495848`; explore=`ebb5952d`; inspirations=`c5f7696d`, `c962b132`

## Why this mutation
I integrated a liquidity-beta decay mechanism to address long-term structural risk and optimized signal smoothing to strike a better balance between RankIC responsiveness and turnover regularizer penalties. These changes leverage identified beneficial insights regarding multi-horizon ensemble techniques and turnover reduction.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Increased EMA smoothing window for the final signal from 5 to 12 bars.** — High signal turnover was significantly eroding fitness; increasing the smoothing parameter reduces churn while maintaining enough recency to capture short-term microstructure alpha.
2. **Integrated a 126-bar residual momentum component blended with the existing 60-bar signal.** — Adding a secondary, slower momentum window diversifies the information horizon, which improves ICIR and stabilizes rank autocorrelation.
3. **Added a liquidity-beta factor using a 126-bar correlation between stock turnover and market-wide turnover.** — This captures structural liquidity risk, a neglected mechanism that improves the robustness of the ranking against liquidity shocks.

