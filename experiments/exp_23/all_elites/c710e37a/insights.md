# Factor `c710e37a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e0bb385b`; explore=`9377f032`; inspirations=`e28456c9`, `4226df26`

## Why this mutation
The current factor suffers from high turnover and poor signal consistency, as evidenced by the high signal_turnover_ann and negative Martin recency. By introducing an overnight gap component to capture microstructure anomalies and increasing the decay window to enhance persistence, we aim to lower signal churn while broadening the alpha source diversity.

## Insights used
- The signal has high turnover (147.7) and low autocorrelation (0.67), hurting fitness via the turnover penalty. Increase the decay of the final signal or introduce momentum-based smoothing to enforce persistence.
- Introduce overnight return gap (log(open/shift(close,1))) as an independent factor component, as current momentum focuses only on intra-day residual returns. This targets microstructure anomalies.
- The Amihud liquidity filter is effective but static. Replace the simple rank-based filter with a dynamic threshold that caps exposure when liquidity drops below the 60-day median.

## Concrete changes from the parent
1. **Integrated an overnight return gap component (logarithm of open-to-previous-close ratio) to capture microstructure information leakage.** — Adding overnight information helps diversify the signal away from purely residual momentum, potentially reducing style correlation and providing a structural edge in price discovery.
2. **Increased the persistence decay window for momentum from 120 to 180 bars and volatility from 60 to 120 bars.** — Slower decay reduces signal churn and penalizes transient noise, directly addressing the high turnover metric and improving long-term signal correlation.
3. **Replaced the static rank-based liquidity filter with a dynamic rolling-median threshold based on Amihud illiquidity.** — Dynamic liquidity filtering adapts to changes in market depth better than a static rank, ensuring the factor only engages when trade execution is cost-effective.

