# Factor `9b85088f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`385deddd`; explore=`3950e125`; inspirations=`8253c0c7`, `10409305`

## Why this mutation
I am introducing a hybrid mechanism that combines the robust volume-weighted price momentum from the high-fitness parent with the liquidity-aware macro-conditioning concepts identified as beneficial from recent exploration. By utilizing a longer smoothing window (45 bars), I mitigate the high-turnover failure identified in the exploration lineage while maintaining the predictive power of price-VWAP deviations.

## Insights used
- The signal information horizon (ic_decay_horizon_raw=1.0) is too short, leading to high turnover (90.2). Increase DECAYLINEAR to 40-60 bars to capture persistent microstructure trends and reduce costs.
- Current price-pressure (C-VWAP) is a strong candidate for a lead-lag mechanism by interacting it with LAGGED market returns, improving beta-residual predictive power.
- Signal turnover (26.1) is high compared to the 10x target. Increase the window of DECAYLINEAR or add a shrinkage factor to price-volume momentum to lower churn.

## Concrete changes from the parent
1. **Integrated a lead-lag interaction between market-residual price pressure and lagged market returns to enhance beta-neutral predictive power.** — By multiplying price divergence with the previous day's market move, the factor accounts for lead-lag effects between specific assets and the index, which improves the residual return prediction captured by the B2 book.
2. **Increased the DECAYLINEAR smoothing window to 45 bars and incorporated a 60-bar liquidity filter.** — Increasing the memory of the signal reduces churn and turnover costs, directly addressing the high turnover observed in previous iterations. The 60-bar liquidity horizon ensures the factor only operates in stable regimes.

