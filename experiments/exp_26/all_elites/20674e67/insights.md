# Factor `20674e67` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`75ddeeb0`; explore=`e30b4e25`; inspirations=`8f6d4011`, `8c23c086`

## Why this mutation
The factor currently suffers from high turnover and style crowding as a momentum clone. By replacing the linear trend with a volume-weighted return trend and integrating an Amihud-liquidity filter, we improve microstructure sensitivity and diversification, aiming for better stability and lower churn.

## Insights used
- style_diversification
- turnover_optimization
- mechanism_innovation

## Concrete changes from the parent
1. **Replaced simple return momentum with volume-weighted return trend using a dynamic Amihud liquidity filter.** — Volume-weighted returns capture institutional conviction better than raw price moves. Applying an Amihud-based liquidity filter (abs(ret)/value) prevents the strategy from chasing illiquid, high-cost names, addressing the crowding issue and improving execution quality.
2. **Increased decay window for the trend component and introduced a non-linear volatility gate.** — Extending the decay window stabilizes the signal and reduces turnover (factor_autocorr_raw). The non-linear Parkinson volatility gate prevents extreme signal attenuation during moderate regimes, which helps in maintaining consistency across time.

