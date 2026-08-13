# Factor `1f693e56` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1f2a17b6`; explore=`16ac3d06`; inspirations=`f2c5f967`, `82485644`

## Why this mutation
I am integrating a volatility-scaled overnight gap signal with an intraday microstructure pressure term to diversify alpha sources. By applying a longer EMA decay for smoothing and using ZSCORE for cross-sectional normalization, I aim to lower signal turnover while maintaining the high rank correlation observed in successful lineage.

## Insights used
- [strategy_mutation][beneficial][high]: The signal turnover is high (124.7) leading to a significant turnover_reg (0.312). Increase the EMA smoothing window for 'gap_signal' from 5 to 20-30 to reduce churn and stabilize the ranking.
- [new_mechanism][beneficial][high]: Integrate intraday 'Price Pressure' by comparing 'close' to 'vwap'. The current gap model ignores intraday mean reversion. Adding (close / vwap - 1) as a return-reversal signal may boost RankIC.
- [strategy_mutation][beneficial][medium]: The 'b2_sharpe' is low (0.539) relative to cumulative PnL. The signal lacks predictability in the tail. Introduce a volatility-scaling term (TS_STD) to inversely weight the signal by recent return volatility.

## Concrete changes from the parent
1. **Increased the EMA window for the overnight gap signal from 5 to 30 bars.** — This change reduces the rank churn (signal turnover) by penalizing high-frequency adjustments that often lack persistence, directly addressing the turnover_reg penalty.
2. **Added an intraday mean-reversion component based on the Close/VWAP deviation.** — Incorporating the difference between price and intraday volume-weighted average price adds a structural microstructure alpha that is uncorrelated with daily return gaps.
3. **Inverse volatility scaling of the composite signal component.** — Scaling the signal by the inverse of 20-day return volatility reduces the impact of 'lottery' stocks and noisy outliers, stabilizing the Beta-Neutral (B2) book performance.

