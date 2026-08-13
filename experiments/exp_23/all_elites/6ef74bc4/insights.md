# Factor `6ef74bc4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1bcb8367`; explore=`d6cf3de8`; inspirations=`0820604b`, `fac46289`

## Why this mutation
I am introducing a multi-factor integration that balances momentum with microstructure frictions while applying an adaptive, non-linear volatility regime gate to improve consistency and dampen extreme drawdowns. By replacing the static ZSCORE Parkinson gate with a logistic decay and incorporating a Corwin-Schultz-like microstructure friction measure, the factor becomes more resilient to volatile regimes while maintaining liquid-only constraints.

## Insights used
- The signal integrates momentum, microstructure, and gap data, but the martin_recency (-3.63) indicates profit inconsistency. The mechanism relies heavily on momentum (60-day) combined with liquidity gates, causing high drawdown.
- Introduce an interaction between cross-sectional volume-price correlation (e.g., CORR(ret, volume)) instead of pure Amihud, as current Amihud metrics show limited predictive edge for recent regimes.
- Incorporate intraday price range ratios (High-Low / Open-Close) to capture intraday momentum exhaustion, complementing the existing overnight vs intraday decomposition.

## Concrete changes from the parent
1. **Implemented a non-linear regime gate using a logistic function of Parkinson volatility.** — Replacing a hard ZSCORE clip with a continuous logistic decay allows for a smoother transition during volatility spikes, protecting the portfolio from sudden high-drawdown episodes without completely exiting positions.
2. **Integrated cross-sectional volume-price correlation and intraday range ratios.** — These features capture momentum exhaustion and flow-price imbalances, providing a structural edge beyond simple price-only momentum, which helps in identifying reversal opportunities.
3. **Increased EMA smoothing window and stabilized signal integration weights.** — Expanding the EMA to 20 days reduces excessive signal turnover, minimizing the impact of the turnover regularizer and ensuring that the factor follows structural trends rather than daily noise.

