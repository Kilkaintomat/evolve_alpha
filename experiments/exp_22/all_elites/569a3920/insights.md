# Factor `569a3920` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`17174cdf`; explore=`06fa9f94`; inspirations=`3f834344`, `6e7c1ade`

## Why this mutation
The parent program suffers from excessive smoothness and stale momentum windows (63d) that lead to low rank_icir_recency. I am replacing the rigid, stale momentum and long-window smoothing with a more reactive blend of shorter-term residual momentum (15d/40d) and a responsive Parkinson-based volatility scaling to better capture fast-decaying microstructure anomalies.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.96) indicates excessive stability; while it lowers turnover, it misses fast alpha. Reduce DECAYLINEAR(..., 30) window to 10-15 to improve signal responsiveness and RankIC decay.
- [strategy_mutation][fragile][high]: Current residual momentum uses a long beta window (63d). The low rank_icir_recency (-0.21) suggests this momentum is stale. Pivot to shorter windows (20d-40d) for residual estimation to improve recent performance.
- [strategy_mutation][beneficial][medium]: The volatility scaler (EMA(TS_STD(ret, 20), 20)) is lagging. Replace with a faster Parkinson range volatility (high/low) to better capture intraday risk and improve Martin ratio.

## Concrete changes from the parent
1. **Shortened residual momentum windows for beta estimation and trend signals from 63d to 40d.** — Long beta windows (63d) delay reaction to structural shifts; 40d balances statistical stability with responsiveness to recent residual performance.
2. **Transitioned from return-based volatility scaling to Parkinson-range based volatility normalization.** — Parkinson volatility (high/low) captures intraday range more effectively than daily return standard deviation, providing a more precise risk-adjustment for microstructure-driven factors.
3. **Reduced signal smoothing from 30d DECAYLINEAR to 15d EMA.** — Excessive smoothing was creating a stale signal (high autocorrelation) that missed fast-moving alpha; reducing the window improves the information horizon.

