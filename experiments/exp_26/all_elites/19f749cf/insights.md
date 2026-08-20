# Factor `19f749cf` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`1de9edd3`; explore=`113e987d`; inspirations=`5c7cab1c`, `ac64e0ba`

## Why this mutation
The new mechanism moves away from pure price-momentum cloning by implementing an intraday microstructure pressure indicator (VWAP vs. Close) that captures liquidity imbalances. This anomaly is fundamentally different from the existing momentum factors, reducing style crowding while adding volume-based depth.

## Insights used
- The current mechanism (5-day price change) is a standard momentum clone, leading to high style correlation. Shift to microstructure-based anomalies like Amihud liquidity or Corwin-Schultz spread to reduce library crowding.
- The factor uses raw close; it ignores volume. Incorporate 'turnover' or 'value' data to measure microstructure pressure (e.g., price vs. VWAP deviation), which provides a distinct mechanism from pure price momentum.

## Concrete changes from the parent
1. **Implemented a microstructure pressure indicator defined as the cross-sectional ZSCORE of the (VWAP - Close) / VWAP ratio.** — This mechanism exploits potential reversals triggered by liquidity-driven price distortions at the end of the day. Using ZSCORE ensures the factor is cross-sectionally normalized, improving robustness against varying stock price levels.
2. **Applied an EMA smoothing layer to the daily microstructure signal.** — Smoothing the signal with EMA reduces unintended high-frequency churn and lowers the annual turnover cost, addressing the signal_turnover_ann penalty identified in the parent metrics.

