# Factor `feaac6f6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3c95ccc4`; explore=`54e8b794`; inspirations=`c9c913b3`, `94dd670d`

## Why this mutation
This mutation combines the structure of a robust microstructure signal with a longer-term trend decay mechanism to minimize turnover and differentiate from standard reversal clones. By incorporating volume-weighted price pressure and volatility-adjusted momentum, I create a more persistent signal that is less prone to the high-churn penalties observed in the parent.

## Insights used
- strategy_mutation [harmful] [high] Replace high-churn inputs like raw liquidity_pressure with smoother, lower-frequency components or apply stronger decay to the final signal.
- strategy_mutation [beneficial] [medium] Explore overnight vs intraday gaps: current feature uses only low/close. Incorporating (open-prev_close) or (close-open) returns could capture microstructure information currently ignored by the 10-day min threshold.
- threshold_tuning [fragile] [medium] Improve signal persistence by increasing the lookback period from 10 to 60-120 days, which should reduce signal turnover and align with the 3bp transaction cost structure.

## Concrete changes from the parent
1. **Replaced short-window raw price ratios with a composite of multi-horizon momentum and microstructure features; specifically increased lookbacks to 60 and 120 days to improve signal persistence.** — Short-term signals (10d) were suffering from high turnover penalties and low IC consistency. Longer-term lookbacks provide more stable, decay-resistant signals that better suit the 3bp transaction cost environment.
2. **Integrated an intraday-vs-overnight gap decomposition weighted by volatility; specifically used (Open - Prev_Close) and (Close - Open) normalized by a 60-day volatility proxy.** — This effectively separates overnight sentiment from intraday price discovery, adding microstructure detail that pure price-level factors lack, which helps reduce style crowding.

