# Factor `63035557` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`791e5f0d`; explore=`92c429bc`; inspirations=`52bb5199`, `ddacea3c`

## Why this mutation
I am adopting a hybrid strategy: preserving the robust trend-consistency and microstructure components of the parent while introducing stronger liquidity constraints and volatility-scaling adjustments to address the excessive turnover and drawdown issues.

## Insights used
- Factor turnover is excessive (signal_turnover_ann=49.4). The EMA(120) is insufficient to constrain churn. Agent should increase smoothing EMA or implement a rank-based autocorrelation constraint during signal synthesis.
- The liquidity filter uses a fixed 5.0 exponent in an exponential rank. This is too aggressive for the 50-stock cross-section. Agent should test a linear scaling to maintain better cross-sectional diversity.
- The final_signal uses Parkinson vol normalization. Since mdd (0.38) is high, the volatility scaling might be amplifying outlier price moves. Use a more robust volatility estimate like EWMA-based daily range.

## Concrete changes from the parent
1. **Replaced the aggressive exponential liquidity penalty with a smoothed, rank-based linear scaling factor.** — The exponential penalty was too restrictive for a limited 50-stock cross-section, causing unnatural rank distributions. Linear scaling promotes better cross-sectional dispersion and diversity.
2. **Substituted the Parkinson volatility adjustment with an EWMA-based daily range normalization.** — Parkinson volatility is prone to capturing intraday noise spikes that amplify outliers. EWMA-based range smoothing provides a more stable, adaptive volatility normalization for risk-parity scaling.
3. **Increased the primary signal smoothing horizon to a 252-day EMA and added a cross-sectional rank autocorrelation constraint.** — Increasing the smoothing window directly targets the high-turnover churn issue identified in the lineage, while autocorrelation control ensures the ranking remains stable and execution-friendly.

