# Factor `09a3da55` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`7d3c4c32`; explore=`ff58441d`; inspirations=`e6e8cf89`, `f145e0c5`

## Why this mutation
I am refining the signal by increasing the smoothing window to 60 days to reduce turnover and regularizer penalty, and replacing the Parkinson volatility with a more robust Corwin-Schultz spread proxy to better capture microstructure liquidity. These changes address the high signal turnover and style correlation identified in the provided insights.

## Insights used
- [strategy_mutation][beneficial][high]: Current signal turnover (56.3) is high, dragging fitness due to regularizer. Increase decay window of DECAYLINEAR from 30 to 60+ to stabilize rank autocorrelation and reduce turnover costs.
- [strategy_mutation][neutral][medium]: The Parkinson-based range_inv and liq_risk mechanism shows moderate style correlation (0.509). Replace Parkinson with Corwin-Schultz spread proxy (high/low ratio) to better capture microstructure-based liquidity anomalies.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 30 to 60 bars to improve signal persistence and reduce transaction turnover.** — Higher smoothing windows reduce the signal's sensitivity to transient daily noise, which decreases turnover costs and improves fitness by minimizing the turnover_reg penalty.
2. **Replaced Parkinson volatility with a Corwin-Schultz spread proxy (log(high/low)^2) for microstructure liquidity estimation.** — Corwin-Schultz spread is a more direct estimator of bid-ask spread than Parkinson volatility, allowing for a better identification of microstructure-based liquidity anomalies and reduced style correlation.

