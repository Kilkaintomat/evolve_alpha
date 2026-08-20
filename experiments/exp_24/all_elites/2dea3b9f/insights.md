# Factor `2dea3b9f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9058fe78`; explore=`5bcf9b99`; inspirations=`e64dbcc5`, `926bd9cd`

## Why this mutation
The prior signal was hampered by high turnover and suboptimal trend-consistency weighting. I have introduced an overnight liquidity gap component and refined the regime filter to use a more responsive 10-day volatility window, better capturing structural trends while reducing noisy microstructure churn.

## Insights used
- turnover_optimization
- mechanism_expansion
- alpha_refining

## Concrete changes from the parent
1. **Integrated an overnight gap component (log(open/previous_close)) scaled by ZSCORE to capture liquidity-driven microstructure anomalies missing in price-only momentum.** — Overnight gaps often reflect information diffusion patterns distinct from intraday trends; incorporating them adds a new source of idiosyncratic alpha that is relatively uncorrelated with pure trend-consistency metrics.
2. **Replaced the 50-day Parkinson-normalized trend persistence with a more reactive 10-day Parkinson window and reduced the weight of the trend consistency component.** — The longer window was blurring structural trend breaks; moving to 10 days improves signal responsiveness to recent volatility regimes, which helps the model adapt faster during market stress.
3. **Increased the DECAYLINEAR smoothing window and adjusted the residual-return weight to favor liquidity-sensitive momentum.** — These changes specifically target the high turnover penalty (34.7) noted in the lineage; by increasing the smoothing duration, we force the model into a slower, more deliberate ranking behavior that directly lowers transaction costs.

