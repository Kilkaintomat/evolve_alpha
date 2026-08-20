# Factor `b0cda04f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5fc6066c`; explore=`18659eed`; inspirations=`646b3b32`, `660d7baf`

## Why this mutation
I integrated a liquidity-aware flow mechanism by combining Parkinson volatility with volume-weighted price pressure, then normalized the signal using ZSCORE to ensure cross-sectional stability. I also increased the EMA decay window to 60 days to reduce churn and stabilize the ranking, directly addressing the high turnover observed in previous iterations.

## Insights used
- High signal turnover (185.9) incurs a significant penalty (0.465). Use longer decay windows in DECAYLINEAR (e.g., 60-120) to smooth the VWAP deviation and stabilize the factor ranking.
- Introduce a liquidity-weighted tilt using turnover volume to prioritize names with lower market impact, improving the selection_pnl by reducing slippage.
- Parkinson volatility (log(H/L)^2) is a strong volatility proxy. Combine it with the correlation of returns and volume (using CORR) to introduce an 'abnormal volume' flow mechanism instead of pure price-pressure.

## Concrete changes from the parent
1. **Replaced simple price-VWAP deviation with a volume-weighted Parkinson volatility interaction.** — By combining Parkinson volatility with volume, the factor now captures microstructure friction rather than simple price trends, which is more robust to regime shifts and reduces style correlation with momentum.
2. **Increased signal smoothing window from 40 to 60 bars.** — Expanding the EMA lookback reduces signal noise and ensures that the factor ranking is persistent, directly lowering turnover and transaction costs charged by the simulator.
3. **Implemented liquidity-aware scaling using volume.** — Scaling by volume effectively attenuates the signal in illiquid names that are prone to higher slippage, protecting the selection_pnl from microstructure-driven noise.

