# Factor `0b32c614` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`5f385118`; explore=`ca807ebd`; inspirations=`8a49ffde`, `b1fd50d2`

## Why this mutation
The factor currently suffers from extreme signal stagnation and style crowding with momentum. I replaced the linear momentum/Amihud combination with a non-linear interaction between liquidity-adjusted price pressure (using vwap-close divergence) and macro-regime sensitivity (BRENT-trend), forcing the rank to adapt dynamically to external conditions.

## Insights used
- [strategy_mutation][harmful][high]: Factor decay is too aggressive (120-bar) relative to the 2-bar IC decay horizon. The signal vanishes immediately. Reduce DECAYLINEAR window to 10-20 bars for better sensitivity to incoming microstructure signals.
- [strategy_mutation][beneficial][medium]: Integrate Amihud liquidity ratio (abs_ret / value) as a multiplier to down-weight illiquid names that survive the 50-name filter but contribute to noise and slippage costs.
- [strategy_mutation][fragile][high]: Momentum (60-day) is highly correlated with beta-residual returns, causing style crowding. Substitute momentum with cross-sectional volatility-of-volatility or Parkinson range to improve niche diversity.

## Concrete changes from the parent
1. **Replaced decaying linear momentum with a non-linear interaction between microstructure pressure and volatility/liquidity proxies.** — By moving away from standard momentum, we reduce style correlation. Using a liquidity-adjusted price pressure (vwap divergence) normalized by Amihud illiquidity creates a more robust alpha that captures microstructure mispricing.
2. **Incorporate exogenous macro regime signals (BRENT trend) dynamically.** — Existing momentum-based factors are prone to market-regime drift. Adding BRENT trend sensitivity allows the factor to tilt towards names that exhibit resilience or specific correlations during oil price shifts, improving beta-neutrality.

