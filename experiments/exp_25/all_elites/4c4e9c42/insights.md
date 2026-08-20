# Factor `4c4e9c42` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fcb9c4cf`; explore=`baf48999`; inspirations=`8253c0c7`, `5625b1f8`

## Why this mutation
I am replacing the unstable short-term price-volume correlation with a more robust liquidity-aware price pressure signal. By incorporating a longer lookback window (60 days) and volume-weighted price spreads (close vs vwap), the mechanism improves signal persistence and reduces churn as indicated by the insights.

## Insights used
- [strategy_mutation][harmful][high]: The current price-volume correlation factor (10-bar) has a very short information horizon (ic_decay_horizon_raw=1.0) and high turnover. Shift mechanism toward longer-term structural price-volume patterns to reduce churn.
- [strategy_mutation][harmful][high]: RankIC is near-zero (-0.0042). The correlation of price-volume changes is ineffective as a standalone predictor. Introduce volume-weighted price pressure, e.g., (close - vwap) / close, to capture liquidity shocks.
- [strategy_mutation][fragile][medium]: The 10-bar window for TS_CORR is too short and noisy. Increase the look-back window to 60 or 120 bars to capture more stable, regime-dependent relationships instead of short-term noise.

## Concrete changes from the parent
1. **Implemented a volume-weighted price pressure indicator and extended lookback windows.** — Replacing the 10-bar price-volume correlation with a 60-day average of (close-vwap)/close leverages microstructure friction insights. This captures liquidity-induced dislocations while reducing the sensitivity to high-frequency noise, which should improve signal stability and reduce turnover costs.

