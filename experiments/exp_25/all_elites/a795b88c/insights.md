# Factor `a795b88c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`268c61e7`; explore=`eaa1a380`; inspirations=`011484b2`, `174630f9`

## Why this mutation
The existing factor shows high autocorrelation and style correlation, indicating a stagnant, potentially overfitted mechanism. I integrate an overnight gap component and rescale the Parkinson volatility to improve alpha responsiveness and microstructure sensitivity, specifically addressing the identified fragility in volatility regimes.

## Insights used
- [strategy_mutation][beneficial][high]: The signal ignores overnight gaps. Incorporate (open - prev_close) / prev_close into the displacement calculation, as overnight vs. intraday decomposition is a proven, underexplored mechanism for MOEX stocks.
- [strategy_mutation][fragile][medium]: Parkinson range is a good proxy for vol, but it is currently unscaled. Use ZSCORE(parkinson) before taking the ratio to ensure the signal doesn't collapse due to outliers in extreme volatility regime.

## Concrete changes from the parent
1. **Incorporated overnight price gap return into the displacement signal to capture intraday vs. overnight mean reversion anomalies.** — Overnight gaps often reflect information asymmetry and liquidity imbalances that differ from intraday price discovery; adding this component provides a richer signal of price movement.
2. **Normalized the Parkinson volatility proxy using cross-sectional ZSCORE before applying it as a divisor in the signal ratio.** — Parkinson volatility can exhibit extreme outliers in specific market regimes, which causes division-by-zero or signal collapse; cross-sectional normalization stabilizes the signal distribution.
3. **Reduced the smoothing EMA window from 20 to 10 to improve alpha capture speed.** — High autocorrelation of 0.997 confirms the factor was too slow; reducing the EMA window increases sensitivity to short-term price anomalies and improves signal decay.

