# Factor `27184dc8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e3cb5a34`; explore=`496ff073`; inspirations=`391cc1b6`, `b1ac8588`

## Why this mutation
Addressed excessive turnover and signal noise by replacing the volatile 20-day Parkinson range with a 126-day lookback, and integrated an intraday price-pressure mechanism (VWAP-Price divergence) to capture microstructure frictions. These changes stabilize the signal, reduce turnover-induced costs, and improve the consistency of the alpha capture.

## Insights used
- [strategy_mutation][harmful][high]: Turnover is excessive (107.3) relative to the regularizer penalty, suppressing fitness. The current DECAYLINEAR(60) is insufficient for stability. Increase the smoothing window or implement a regime-switching floor.
- [strategy_mutation][beneficial][medium]: Parkinson range normalization (h / lo) provides robust volatility scaling, but using a 20-day mean is too reactive. Use longer lookback (e.g., 60 or 126) to reduce noise in the denominator.
- [strategy_mutation][beneficial][high]: Integrate a new mechanism: Intraday price pressure indicator (close vs VWAP) to complement the existing volume ratio, focusing on microstructure frictions rather than just price-volume trends.

## Concrete changes from the parent
1. **Increased the lookback window for volatility scaling (Parkinson range) from 20 to 126 days.** — Longer-term volatility estimates are more stable and less prone to the noise of short-term spikes, reducing signal churn and improving the robustness of the volatility-normalized factor.
2. **Integrated an intraday price-pressure indicator using the divergence between Close and VWAP.** — This mechanism captures short-term microstructure friction and liquidity imbalances, adding a new source of alpha that is decorrelated from pure return momentum.
3. **Increased the DECAYLINEAR smoothing window to 90 days with a regime-adjusted floor.** — A longer smoothing window directly addresses the excessive turnover identified in the lineage, allowing the factor to remain persistent while reducing the impact of the turnover penalty on fitness.

