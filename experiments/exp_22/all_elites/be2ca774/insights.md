# Factor `be2ca774` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`188b2ee3`; explore=`5c85d09f`; inspirations=`0d8f5832`, `457cf0db`

## Why this mutation
This model blends the liquidity-aware momentum from the high-fitness parent with microstructure-based path quality signals to reduce style crowding and improve consistency. By integrating Amihud-like turnover sensitivity and volatility scaling, we aim to improve the poor Martin ratio and reduce style correlation while maintaining the strong RankIC performance observed in the parent lineage.

## Insights used
- The momentum signal (c-shift(c,10))/val is a standard momentum variant. Style correlation is high (0.744); mutation should incorporate microstructure signals like Amihud or Corwin-Schultz to reduce style crowding.
- Signal turnover (49.3) is too high, causing a 0.123 penalty. Increase EMA smoothing lag from 5 to 20 or use a more persistent liquidity-adjusted decay to lower turnover.
- Martin recency is poor (-3.529), indicating inconsistent performance across regimes. Introduce a volatility-scaling term (e.g., divide by TS_STD of returns) to handle market regime shifts.

## Concrete changes from the parent
1. **Integrated an Amihud-style liquidity impact measure by normalizing price changes by ruble turnover; specifically modified the momentum component to use (adj_close - SHIFT(adj_close, 20)) / value.** — This replaces the simple 10-day price momentum with a liquidity-adjusted trend, reducing style correlation by accounting for the ruble-volume cost of the price move.
2. **Increased the EMA smoothing horizon from 5 to 20 days and applied volatility scaling using the rolling standard deviation of daily returns.** — Increasing the EMA window lowers signal turnover, reducing the turnover penalty. Dividing by TS_STD scales the factor by recent realized volatility, helping to stabilize performance across different market regimes and improving the Martin ratio.

