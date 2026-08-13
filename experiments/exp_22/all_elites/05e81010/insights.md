# Factor `05e81010` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`704d4035`; explore=`d15f5b7f`; inspirations=`e2df3fed`, `3da2e1a0`

## Why this mutation
Increased the EMA smoothing window from 10 to 30 to reduce excessive churn and turnover costs, addressing high signal turnover. Incorporated an Amihud-style liquidity metric (value/abs(ret)) to refine stock selection as a new mechanism, and replaced the raw pressure mid-point calculation with standardized Z-scores for better cross-sectional stability.

## Insights used
- [turnover_optimization][harmful][high]: High factor_autocorr_raw (0.94) and signal_turnover_ann (65.5) indicate the EMA(..., 10) smoothing is insufficient, leading to high turnover penalties. Increase EMA window to 20-30 to decrease churn.
- [mechanism_expansion][beneficial][medium]: The current signal lacks liquidity-based anomalies. Add an Amihud-style liquidity metric (value / abs(ret)) to refine the ranking of the 50-stock pool.
- [threshold_tuning][fragile][medium]: The pressure signal (c - ohlc_mid) / range uses raw price levels which may be unstable. Use ZSCORE(pressure) to normalize the cross-sectional distribution and reduce sensitivity to outliers.

## Concrete changes from the parent
1. **Increased the signal smoothing EMA window and introduced Z-score normalization for microstructure metrics.** — Increasing the EMA window from 10 to 30 reduces signal churn, thus decreasing turnover costs. Z-score normalization makes the internal pressure signal more robust to outliers and improves cross-sectional comparability.
2. **Integrated an Amihud-style liquidity metric: Value divided by absolute daily returns.** — Liquidity-based anomalies are potent alpha drivers in the MOEX universe; adding this as a distinct factor component forces the model to weigh the impact of liquidity on price discovery.

