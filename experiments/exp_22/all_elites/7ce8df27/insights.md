# Factor `7ce8df27` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b41687a7`; explore=`56272745`; inspirations=`41b434bf`, `c318abb5`

## Why this mutation
The existing factor shows high turnover and relies on noisy short-term components. I am reducing signal churn by extending the overnight drift window and replacing the unstable Amihud shock with a more robust Corwin-Schultz microstructure spread, targeting lower signal turnover and improved RankIC stability.

## Insights used
- High signal turnover (111.9) significantly reduces fitness. Replace high-frequency components like 'overnight_drift' (20d EMA) with longer-horizon signals (60d-126d) to reduce rank autocorrelation and turnover costs.
- Amihud_shock adds noise. Replace with Corwin-Schultz spread estimation (high/low price ratio) to better capture liquidity-driven alpha without the instability of log-transformed Amihud.

## Concrete changes from the parent
1. **Replaced the high-turnover 20d overnight drift with a 60d exponentially weighted moving average.** — Extending the lookback window of the overnight drift signal reduces the frequency of signal reversals and lowers annual turnover costs, improving the net fitness after the turnover penalty.
2. **Swapped log-transformed Amihud shock for a Corwin-Schultz-based microstructure spread estimator.** — Corwin-Schultz provides a more stable liquidity proxy than volume-based Amihud measures, which helps maintain cross-sectional consistency and lowers style correlation with liquidity anchors.

