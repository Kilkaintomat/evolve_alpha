# Factor `bf540b31` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3e304395`; explore=`d7390f6d`; inspirations=`3f7be14a`, `2f11b1b9`

## Why this mutation
This model abandons the high-churn volume-ratio approach of the inspiration in favor of a microstructure-based 'VWAP Pressure' signal. By calculating the deviation of closing prices from the volume-weighted average price (VWAP) and smoothing it with a long-horizon EMA, we capture persistent liquidity leakage while reducing turnover through path-quality-aware regularization.

## Insights used
- The volume RSI logic is a style clone of momentum/reversal. Introduce microstructure data like vwap-to-close deviation or Corwin-Schultz spread to capture genuine liquidity-driven anomalies.
- Signal turnover (54.3) is too high for the current logic, leading to a significant turnover penalty (0.136). Increase EMA window or apply stronger smoothing to force a lower-churn ranking (autocorr target > 0.9).
- Introducing a DECAYLINEAR or EMA on the final factor output will slow the ranking, reducing turnover and potentially improving the Martin ratio.

## Concrete changes from the parent
1. **Implemented 'VWAP Price Pressure' as the primary signal: (Close/VWAP - 1) smoothed over a 60-bar window.** — VWAP pressure captures microstructure-level liquidity imbalances that are distinct from standard momentum, reducing our style correlation with saturated factors.
2. **Applied stronger temporal smoothing using DECAYLINEAR(60) to the final rankable factor.** — High turnover was the primary drag on fitness. Smoothing the signal across a quarter-year horizon forces lower churn, aligning with the target autocorrelation (>0.9) and reducing turnover penalties.

