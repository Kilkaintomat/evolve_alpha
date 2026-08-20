# Factor `1d5052f5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`011484b2`; explore=`1d57894b`; inspirations=`174630f9`, `7d5947c2`

## Why this mutation
Acting on the harmful insight that existing EMA-based momentum is too slow (factor_autocorr_raw 0.957), I introduce a dual-component signal combining microstructure pressure (Close/VWAP) with a faster 5-day reversal. By incorporating Parkinson range volatility scaling, I improve tail risk management and cross-sectional robustness, addressing the high MDD metrics observed in recent generations.

## Insights used
- The 20-bar EMA smoothing is excessive, leading to a high factor_autocorr_raw (0.957) and slow signal decay. Replace standard EMA with a shorter window or decay-linear weighting to improve reactivity.
- MDD is high (0.5263); add a volatility-scaling term using Parkinson range (High/Low) to better estimate intraday noise than the current 20-bar rolling standard deviation of returns.
- Introduce intraday gap (open/close) or overnight-to-intraday decomposition. The current 20-day momentum is saturated; capturing microstructure frictions like the overnight jump provides a distinct mechanism.

## Concrete changes from the parent
1. **Implemented a dual-component signal blending microstructure pressure (deviation from VWAP) and short-term reversal (5-day return) with volatility-scaling using Parkinson range.** — This transition replaces simplistic momentum with microstructure-focused indicators, reducing style correlation and improving reactivity to intraday price friction.
2. **Applied cross-sectional ZSCORE normalization to individual signal components before summation and final ranking.** — Standardizing components ensures that the reversal and pressure signals contribute equally to the final factor, preventing one component from dominating due to scale differences.

