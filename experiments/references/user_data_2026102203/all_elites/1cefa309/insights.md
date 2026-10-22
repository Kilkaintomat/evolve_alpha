# Factor `1cefa309` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`f3eb8cd3`; explore=`ba2ddd11`

## Why this mutation
The current factors rely on saturated style anchors (simple volatility and return reversal). I am introducing a liquidity-aware microstructure signal (VWAP deviation normalized by relative turnover) to capture information diffusion frictions, which is a structurally different anomaly from pure momentum or volatility rankers.

## Insights used
- Leverage microstructure information by using VWAP pressure (close/vwap) or turnover-conditioned returns to move away from the saturated low-volatility factor family.
- Replace with liquidity-conditioned reversal using Amihud (abs(ret)/value) or volume-weighted price deviations (close/vwap) to capture microstructure frictions rather than pure price momentum.

## Concrete changes from the parent
1. **Implemented a liquidity-conditioned microstructure signal using the ratio of closing price to VWAP, adjusted for turnover-based liquidity constraints.** — By comparing the closing price to the VWAP, we capture intraday price pressure (buy/sell imbalances). Normalizing this by relative turnover prevents noisy low-liquidity assets from dominating the cross-section, which improves the signal-to-noise ratio compared to raw return-based factors.

