# Factor `b1762829` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fc20d929`; explore=`b641fbef`; inspirations=`3c92e39f`, `3fedaf29`

## Why this mutation
I integrated liquidity-conditioned microstructure pressure to address the signal-to-noise ratio in volume-weighted trends, while simplifying the ZSCORE pipeline to preserve amplitude. By balancing the gap-reversal logic with a volatility-weighted conviction component, the mechanism becomes more robust to regime-driven volatility shifts.

## Insights used
- mechanism_expansion
- strategy_mutation
- threshold_tuning

## Concrete changes from the parent
1. **Integrated liquidity-conditioned microstructure pressure by scaling Close-VWAP pressure against a rolling median of Amihud-style illiquidity (abs(ret)/vol).** — Standard volume-weighted price pressure is prone to noise; conditioning on liquidity ensures the factor focuses on regimes where price movement genuinely reflects supply-demand imbalances, stabilizing rank IC.
2. **Simplified normalization by replacing component-wise ZSCORE with a single final cross-sectional ZSCORE.** — Multiple ZSCORE transformations often truncate signal distribution and suppress magnitude information; consolidating the normalization preserves information about conviction strength.
3. **Added a volatility-scaled gap-reversal signal (gap * volatility_scaler).** — Overnight gaps often signal mean reversion; scaling by the inverse of recent volatility dynamically adjusts the signal's sensitivity to regime-based risk, enhancing overall performance in beta-neutral books.

