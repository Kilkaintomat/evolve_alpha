# Factor `47908c30` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c03d8f02`; explore=`a01281c7`; inspirations=`704d4035`, `d15f5b7f`

## Why this mutation
Acting on high signal turnover and poor beta-neutral performance, I introduced a reg-beta residualization layer and non-linear regime interactions with USDRUB. These changes replace rigid linear scaling with robust, sign-based regime signals to improve consistency (martin_recency) and reduce beta-exposure.

## Insights used
- signal_neutralization
- regime_sensitivity
- turnover_reduction

## Concrete changes from the parent
1. **Implemented REGBETA residualization on returns to isolate stock-specific alpha from market beta, replacing raw momentum with beta-residualized momentum.** — Neutralizing beta ensures the signal captures idiosyncratic performance rather than market drift, which is critical for the long-short book performance and improves the beta-neutral Sharpe ratio.
2. **Replaced linear USDRUB regime interaction with a sign-based logic: factor * np.sign(EMA(usdrub.pct_change(), 60)).** — Linear interactions with macro variables are often regime-fragile; sign-based logic provides a more robust, stable conditional filter that persists across different market environments.
3. **Reduced smoothing decay window from 10 to 5 bars and added a volatility-dampening layer using Parkinson range.** — Shortening the decay improves responsiveness to short-term reversals while Parkinson range provides more accurate volatility scaling than TS_STD, reducing the noise-driven turnover of the signal.

