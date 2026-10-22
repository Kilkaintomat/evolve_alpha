# Factor `0dd4596f` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`f3eb8cd3`; explore=`ba2ddd11`

## Why this mutation
The current factors are saturated style clones of momentum/volatility. I am implementing a microstructure-based alpha factor using the ratio of daily close price to VWAP, adjusted for turnover, to capture intraday price pressure and liquidity frictions, which is a novel mechanism compared to the momentum/volatility baselines.

## Insights used
- Leverage microstructure information by using VWAP pressure (close/vwap) or turnover-conditioned returns to move away from the saturated low-volatility factor family.
- Replace with liquidity-conditioned reversal using Amihud (abs(ret)/value) or volume-weighted price deviations (close/vwap) to capture microstructure frictions rather than pure price momentum.

## Concrete changes from the parent
1. **Constructed a microstructure-based factor using the ratio of daily close to VWAP, representing intraday price pressure.** — VWAP pressure (Close / VWAP) captures short-term microstructure inefficiencies where trades execution against the average price reveals latent demand or supply. This deviates from saturated momentum/reversal factors.
2. **Applied cross-sectional ranking to the microstructure signal, further refined by turnover-based weighting.** — Conditioning the signal on turnover helps avoid noise in illiquid names and ensures that the alpha signal is reflective of actual market participation, improving the robustness of the cross-sectional ordering.

