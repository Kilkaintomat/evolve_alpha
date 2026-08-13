# Factor `37f2762e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`eed5ee21`; explore=`e76ae531`; inspirations=`1d3dfb05`, `95b02dd8`

## Why this mutation
I am replacing the high-correlation price-channel mechanism with a liquidity-aware microstructure signal (Amihud-based) to reduce style crowding and improve novelty. By incorporating a volatility-modulated intraday pressure term, the factor differentiates between temporary liquidity-driven noise and fundamental trend information.

## Insights used
- [style_diversification][harmful][high]
- [microstructure_integration][beneficial][high]
- [mechanism_expansion][beneficial][medium]

## Concrete changes from the parent
1. **Replaced the RSV (Relative Strength Value) channel-position signal with a volatility-normalized Amihud illiquidity proxy.** — The previous range-bound momentum signal was highly correlated with standard library anchors. By focusing on the ratio of absolute returns to dollar turnover, we capture structural microstructure information that is less crowded and more robust to regime shifts.
2. **Added a volatility-modulation layer using Parkinson range and daily return standard deviation to dampen signal strength in high-volatility regimes.** — High volatility often signals structural regime shifts where simple momentum fails. Normalizing by Parkinson volatility provides a risk-adjusted weight that keeps the signal focused on stable trend environments, improving the Martin ratio.

