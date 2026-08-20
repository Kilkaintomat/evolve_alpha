# Factor `049c255c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`def4d358`; explore=`1d125e63`; inspirations=`6ce2197e`, `26fc585b`

## Why this mutation
The previous implementation failed due to extreme noise and high turnover. I have replaced the unstable Amihud liquidity interaction with a volatility-normalized price-VWAP deviation, integrated a decay-linear smoothing mechanism to prioritize recent information, and ensured the beta-residualization is more robust by using a trailing regbeta to isolate idiosyncratic alpha.

## Insights used
- turnover_reduction
- mechanism_diversification
- signal_horizon

## Concrete changes from the parent
1. **Replaced high-volatility liquidity interaction with a volatility-adjusted price-to-VWAP pressure signal.** — Volatility-adjusted metrics are more stable than raw liquidity proxies, preventing noise in low-turnover regimes and improving rank consistency.
2. **Switched from simple 10-bar EMA to DECAYLINEAR(..., 20) for factor smoothing.** — DECAYLINEAR assigns higher weights to recent observations compared to EMA, allowing the signal to react faster to recent alpha shifts while maintaining the necessary persistence to reduce turnover costs.

