# Factor `41af55b2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`63e90003`; explore=`1020b9a0`; inspirations=`dcc1fcb8`, `4c2a085a`

## Why this mutation
The model integrates a decay-weighted Parkinson volatility gate to address the poor Martin ratio and high MDD, while introducing an Amihud-weighted microstructure mean-reversion component to improve responsiveness. By balancing macro-regime signals (FX/Commodity trends) with volume-weighted information diffusion, the mechanism targets both beta-neutral skill and turnover efficiency.

## Insights used
- [strategy_mutation][beneficial][high]: The volatility dampener (Parkinson range gate) uses a 60-day mean. Improve MDD by replacing the 60-day mean with a decay-weighted Parkinson volatility, better reflecting recent risk shifts.
- [strategy_mutation][beneficial][medium]: The micro_reversion (close/vwap - 1) is a standard mean-reversion signal. Introduce an Amihud liquidity interaction term to weight this signal by how easily the price can be pushed away from VWAP.
- [mechanism_expansion][beneficial][high]: Introduce a macro-conditioned tilt using sign(USDRUB_trend) * factor to adjust the exposure, as the current model ignores exogenous context despite it being available in the panel.

## Concrete changes from the parent
1. **Replaced simple 60-day mean Parkinson volatility with a decay-weighted Parkinson proxy.** — Decay-weighted windows react faster to recent market regime shifts, reducing the impact of stale volatility signals and helping to dampen drawdown (MDD) more effectively.
2. **Introduced an Amihud liquidity interaction term to the microstructure mean-reversion component.** — Weighting mean-reversion by Amihud (ret.abs / value) ensures the signal prioritizes assets where price deviations are more likely to be noise (mean-reverting) rather than information-driven, improving signal consistency.
3. **Integrated a macro-conditioned exposure tilt using USDRUB and Brent price trends.** — Exogenous macro-context allows the model to scale its exposure to risk-on/risk-off regimes, enhancing the beta-neutral book's adaptability to changing liquidity and currency environments.

