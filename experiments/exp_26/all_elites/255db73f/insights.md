# Factor `255db73f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9541a28e`; explore=`2b547bd7`; inspirations=`ac2d905b`, `f9df3cc0`

## Why this mutation
I am combining the structural mean-reversion core of Parent 1 with the liquidity-aware microstructure signal of Parent 2, injecting a VWAP-pressure mechanism to improve decay and persistence. This reduces signal churn (improving turnover_reg) and targets the beta-neutral book by focusing on relative price-volume anomalies rather than raw returns.

## Insights used
- The current factor mimics momentum by using a 12-bar moving average of (H+L+C)/3. Excessive churn (100.4 annual turnover) and style correlation (0.768) suggest this is a style clone.
- The correlation term (adv20, low) is a weak signal. Replacing this with a Volume-Weighted Average Price (VWAP) pressure indicator (close vs vwap) would likely enhance cross-sectional predictive power.
- The signal information horizon is 1 bar (ic_decay_horizon_raw=1.0), meaning it dies instantly. The mechanism must shift from pure price-delta to structural microstructure metrics like Corwin-Schultz spreads or intraday gaps.

## Concrete changes from the parent
1. **Implemented a VWAP-pressure signal (Close / VWAP - 1) as a base microstructure anomaly, replacing simple price-delta components.** — VWAP metrics capture intraday execution pressure. By using the ratio of close to VWAP, we identify persistent mispricing relative to volume-weighted benchmarks, which is inherently more stable than raw daily price deltas.
2. **Applied an EMA-based decay to the microstructure signal and introduced liquidity-conditioning.** — Standard moving averages (12-bar) are too responsive, causing high churn. Switching to EMA (window=20) adds the necessary memory to smooth transitions, reducing the turnover regularizer penalty.

