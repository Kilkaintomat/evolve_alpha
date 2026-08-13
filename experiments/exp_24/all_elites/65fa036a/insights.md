# Factor `65fa036a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7ad2a159`; explore=`4331d3d5`; inspirations=`9c8944fb`, `d751a6fb`

## Why this mutation
I am replacing the turnover-weighted VWAP drift with a decay-smoothed, rank-neutralized microstructure signal that incorporates volume-price correlation to capture institutional flow. By shifting from simple turnover weighting to a rank-normalized interaction and reducing the decay window, I expect to improve signal responsiveness while lowering transaction costs.

## Insights used
- [strategy_mutation] (beneficial) (high): Replace close-price slope with liquidity-based signals.
- [strategy_mutation] (beneficial) (high): Incorporate volume-price interplay.
- [mechanism_tuning] (beneficial) (high): The 60-day DECAYLINEAR on VWAP-drift is too slow, given the ic_decay_horizon of 40.

## Concrete changes from the parent
1. **Replaced turnover-weighted drift with a rank-normalized interaction of VWAP-divergence and price-volume correlation.** — Moving to rank-based interaction ensures the factor is robust to extreme turnover values and provides better cross-sectional stability by focusing on relative positioning rather than absolute magnitude.
2. **Reduced DECAYLINEAR window from 60 to 20 bars.** — Decreasing the smoothing window aligns the signal horizon more closely with the observed information decay of ~40 bars, preventing signal lag and improving responsiveness to microstructure shifts.

