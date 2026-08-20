# Factor `d927402c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e29e74cc`; explore=`085b49ad`; inspirations=`82651b54`, `de59b3b4`

## Why this mutation
Increased signal smoothing to balance the turnover penalty and improved the microstructure mechanism by transitioning from VWAP deviation to a more robust Corwin-Schultz spread proxy. The combination of structural liquidity measurement and reduced signal churn targets a better alignment with the 252-bar recency-weighted fitness metric.

## Insights used
- [turnover_optimization]
- [mechanism_design]
- [threshold_tuning]

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 80 to 200 bars.** — High annual turnover (33.8) is penalizing fitness. Extending the smoothing window reduces rank volatility and lowers the annual turnover rate, helping optimize the turnover regularizer.
2. **Replaced VWAP deviation with a Corwin-Schultz spread proxy.** — The Corwin-Schultz spread is a more theoretically sound measure of intraday microstructure friction than simple VWAP deviation, providing a more stable and reliable source of alpha.
3. **Integrated a macro-beta filter using RUONIA changes for regime conditioning.** — Replacing the noisy tanh-based market trend mask with a direct sensitivity to interest rate environments allows the signal to be more responsive to regime-shifting macro factors.

