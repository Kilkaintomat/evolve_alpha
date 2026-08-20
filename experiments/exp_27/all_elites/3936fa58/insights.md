# Factor `3936fa58` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3fd93053`; explore=`0df13fa1`; inspirations=`413b2e9d`, `761389d7`

## Why this mutation
The current alpha signal suffers from high turnover and extreme persistence that masks short-term predictive signals. I have introduced an Amihud-based liquidity shock component to differentiate from standard momentum while extending decay windows to balance responsiveness with turnover costs.

## Insights used
- turnover_optimization
- mechanism_mutation
- model_structure

## Concrete changes from the parent
1. **Integrated an Amihud illiquidity shock component (turnover divided by absolute return) to replace the saturated mean reversion mechanism.** — Standard momentum and reversal signals are highly crowded. Amihud shocks capture microstructure risk and liquidity demand, which provides a novel, less correlated source of alpha that fits the beta-neutral framework.
2. **Moved from RANK to ZSCORE for the intermediate signal transformation and final output.** — ZSCORE preserves relative signal intensity and distance between outliers, which is crucial for the beta-neutral projection to successfully exploit the tails of the distribution without the compression inherent in RANK.
3. **Increased DECAYLINEAR smoothing window from 20 to 60 bars.** — The 20-bar window was creating excessive turnover (28.4). Increasing the smoothing window aligns the signal persistence with the 126-bar evaluation blocks, directly addressing the turnover regularizer penalty while reducing noise-driven churn.

