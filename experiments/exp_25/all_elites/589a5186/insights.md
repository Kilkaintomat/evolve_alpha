# Factor `589a5186` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`584d3ae3`; explore=`c4489eae`; inspirations=`72be62d8`, `cbc3c388`

## Why this mutation
This evolution combines the high-conviction microstructure signal of the first parent with the robust liquidity/volatility dampening mechanism of the second, addressing the turnover penalty that has historically plagued these programs. By introducing a smoother regime-gate and adapting the decay horizon, we expect to reduce churn while preserving the signal's information persistence.

## Insights used
- strategy_mutation
- threshold_tuning
- turnover_optimization

## Concrete changes from the parent
1. **Implemented a sigmoid-based regime-gate for USDRUB volatility, replacing the noisy binary sign() transition.** — Binary gates often lead to high-frequency signal flipping. A smoothing sigmoid function on the macro trend ensures more stable regime transitions, which is vital for maintaining low signal turnover.
2. **Integrated an Amihud-like illiquidity filter into the core alpha component, normalizing pressure by absolute return over value.** — Standard pressure metrics are fragile in low-liquidity states. Weighting by illiquidity ensures the signal only captures alpha where price-impact frictions are empirically present rather than where noise dominates.
3. **Increased the DECAYLINEAR smoothing window to 30 days to align with the empirical IC decay horizon.** — Empirical decay horizons were measured at 40 bars; using a 10-day window was causing excessive signal churn. Increasing the window aligns the signal's life-cycle with its true information persistence.

