# Factor `e78b15ac` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`baf48999`; explore=`fcb9c4cf`; inspirations=`8253c0c7`, `2737be8a`

## Why this mutation
This factor combines a microstructure-based price-pressure signal (close-vwap) with a macro-conditioned filter (Brent oil trend) to differentiate from pure price-volume clones. By extending the lookback window to 60 days and incorporating volume-weighted features, we improve signal stability and reduce turnover, which were identified as critical bottlenecks in the parent factors.

## Insights used
- [strategy_mutation][harmful][high]: The current price-volume correlation factor (10-bar) has a very short information horizon (ic_decay_horizon_raw=1.0) and high turnover. Shift mechanism toward longer-term structural price-volume patterns to reduce churn.
- [strategy_mutation][beneficial][high]: Factor signal_turnover_ann is 83.3, causing a turnover_reg of 0.208, which significantly hurts the fitness score. Implement smoothing (e.g., EMA) on the output factor to decrease signal turnover.
- [turnover_optimization][rigid][high]: The 6-bar window is too short, causing high turnover (114.4) and negative fitness due to turnover regularizer. Increase lookback window to 20-60 bars to reduce churn and improve signal stability.

## Concrete changes from the parent
1. **Integration of volume-weighted price pressure (close/vwap) with a 60-bar lookback window to capture persistent microstructure frictions.** — Replacing simple return-based momentum with price/vwap differentials better captures liquidity-related anomalies. A 60-bar window provides a more stable foundation than the previous 6-10 bar windows, directly addressing the high turnover and low IC decay observed in lineages.
2. **Applied time-series smoothing (EMA) to the factor output to dampen high-frequency noise and lower transaction costs.** — Signal turnover was penalized heavily in the fitness calculation (signal_turnover_ann ~114). Smoothing the final factor output ensures that daily signals are more stable, reducing unnecessary trading and improving the net PnL.
3. **Introduced a macro-conditioning factor by multiplying the primary signal with the recent trend of Brent oil prices.** — Adding Brent trend context helps decorrelate the factor from pure price-momentum, addressing the 'style_max_corr' issue and providing a behavioral justification for why the factor might persist across different market regimes.

