# Factor `82f47ac3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`96d7924b`; explore=`4ada76cd`; inspirations=`1cd8c57a`, `6c171880`

## Why this mutation
I am combining the most successful elements from parent 1 (overnight gap and lead-lag logic) with structural improvements from the inspiration set to address the excessive turnover and low IC. By implementing microstructure signals like VWAP-Close divergence scaled by Parkinson volatility and moving to a rank-based normalization, I expect to achieve a more persistent and robust alpha that survives cost-intensive backtesting.

## Insights used
- Current turnover (47.1) is high relative to the slow-signal goal (<=10). The decay window of 10 is too short. Increase DECAYLINEAR window to 40-60 to reduce churn and stabilize the ranking.
- The signal combines overnight gap and market lead-lag returns. The IC is near zero (-0.0003), suggesting these components may be canceling each other out. Test them individually to isolate predictive edge.
- The factor lacks microstructure signals. Integrate Amihud liquidity or Corwin-Schultz spread (high/low price ratio) to differentiate between price moves driven by information versus liquidity-driven temporary noise.

## Concrete changes from the parent
1. **Replaced ZSCORE with RANK normalization and increased smoothing window from 10 to 50.** — RANK is more robust against cross-sectional outliers than ZSCORE, and increasing the DECAYLINEAR window to 50 significantly reduces signal churn, directly addressing the high turnover penalty observed in the lineage.
2. **Integrated a microstructure signal based on Close-VWAP divergence scaled by Parkinson volatility.** — This mechanism captures price pressure (informed vs. noise) which is a well-documented persistent anomaly. Parkinson volatility scaling ensures that the signal is muted in high-noise, high-volatility regimes.

