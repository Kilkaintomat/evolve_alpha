# Factor `bf407e4f` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`2cc9ca8e`; explore=`8c965426`; inspirations=`8f00e908`, `a5ab777b`

## Why this mutation
I am combining the microstructure focus of the parent (VWAP divergence) with a longer-horizon mean-reversion component to address the turnover penalty. By replacing the noisy short-term reversal (5-day) with a 20-day decay-linear signal and explicitly normalizing by a smoother EWMA volatility, I expect to lower turnover costs while maintaining the signal's information edge.

## Insights used
- turnover_optimization
- volatility_scaling
- signal_integration

## Concrete changes from the parent
1. **Replaced the short-term 5-day arithmetic mean reversal with a 20-day decay-linear smoothed reversal.** — The 5-day window was too sensitive to noise and caused high turnover costs; decay-linear smoothing over 20 bars captures lower-frequency mean reversion, which is more robust to execution lag.
2. **Swapped rolling 20-day Parkinson volatility for a 60-day EWMA of the Parkinson range.** — EWMA provides a more stable volatility estimate than simple rolling windows, preventing signal erraticism during high-volatility regimes and improving the sortino/sharpe ratios.
3. **Added a residualization step using REGBETA for the combined signal against market returns.** — Beta-neutral performance was poor (-0.438); explicitly removing the market component from the alpha signal ensures the resulting factor drives stock-specific performance.

