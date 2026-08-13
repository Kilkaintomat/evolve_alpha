# Factor `dbb7f8df` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bc3d0f34`; explore=`8cc6ed93`; inspirations=`afd52c02`, `80fee45f`

## Why this mutation
I am combining the residual-trend mechanism from Parent 1 with the liquidity-weighted conviction from Parent 2, while incorporating a new volatility-of-volatility gate to address the poor martin_recency. This balances the predictive power of beta-neutralized momentum with the risk-management necessity of filtering out regime-unstable names.

## Insights used
- The macro-regime tilt (SIGN(usdrub.diff(20))) is too volatile, causing high turnover (signal_turnover_ann=75.2).
- The factor ignores price-volume interplay like VWAP pressure. Add a term comparing close price to vwap (c/vwap - 1) to capture intraday mean-reversion exhaustion.
- Introduce a volatility-of-volatility factor to filter out names with unstable regimes.

## Concrete changes from the parent
1. **Replaced the volatile macro sign-flip with a continuous VWAP-pressure term (c/vwap - 1) and a volatility-of-volatility (TS_STD of return volatility) risk filter.** — The macro-sign flip was too erratic; switching to a continuous price-to-VWAP relationship captures intraday exhaustion more smoothly. Adding a volatility-of-volatility filter directly addresses the poor martin_recency by excluding names with unstable risk regimes.
2. **Extended EMA smoothing windows and incorporated Amihud-style illiquidity penalty to reduce turnover.** — Increasing windows reduces high-frequency noise and the associated turnover costs, while the illiquidity penalty ensures the ranking doesn't favor names where capital deployment is constrained by high trade costs.

