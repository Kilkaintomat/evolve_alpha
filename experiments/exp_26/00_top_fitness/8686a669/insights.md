# Factor `8686a669` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`068e918b`; explore=`9678f328`; inspirations=`c9245bc9`, `64f9e0b9`

## Why this mutation
The current factor suffers from excessive churn and volatility-induced drawdown. By replacing the noisy 2-bar Corwin-Schultz proxy with a more robust Parkinson volatility dampener and smoothing the signal with a 20-day EMA, we improve rank stability and reduce turnover, while the added intraday drift signal provides microstructure-alpha diversification.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_diversification][fragile][medium]
- [risk_adjusted_performance][harmful][high]

## Concrete changes from the parent
1. **Replaced the noisy 2-bar Corwin-Schultz liquidity gate with a 60-day Parkinson range-based volatility dampener.** — Parkinson volatility is more stable than high/low ratio spikes, effectively filtering out noisy microstructure regimes while acting as a structural low-volatility tilt to improve drawdown consistency.
2. **Adjusted the signal synthesis to include a stronger intraday pressure component and increased smoothing to a 20-bar EMA.** — Increasing the EMA window from 12 to 20 directly addresses the identified excessive turnover (56.4) while maintaining the predictive power of the microstructure/momentum blend.

