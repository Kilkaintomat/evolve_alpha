# Factor `25794ea2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`17228ac6`; explore=`63e90003`; inspirations=`03562906`, `67fa6b8b`

## Why this mutation
I am refining the momentum and macro-gating components while replacing the rigid Parkinson-based volatility dampener with a more responsive decay-weighted Parkinson measure. By introducing a volume-weighted liquidity filter and shortening the final EMA rank smoothing window, I aim to improve signal freshness and reduce the high factor autocorrelation without sacrificing the proven structure.

## Insights used
- [strategy_mutation][beneficial][high]: The volatility dampener (Parkinson range gate) uses a 60-day mean. Improve MDD by replacing the 60-day mean with a decay-weighted Parkinson volatility, better reflecting recent risk shifts.
- [threshold_tuning][fragile][medium]: Factor autocorrelation (0.919) is high, indicating slow turnover but potential stagnation. Reduce the EMA smoothing window of the final rank from 5 to 3 to increase signal freshness.
- [strategy_mutation][beneficial][medium]: The micro_reversion (close/vwap - 1) is a standard mean-reversion signal. Introduce an Amihud liquidity interaction term to weight this signal by how easily the price can be pushed away from VWAP.

## Concrete changes from the parent
1. **Replace static rolling means in volatility gating with decay-weighted windows to better reflect recent risk regimes.** — Decay-weighted windows (DECAYLINEAR) adapt faster to sudden market volatility spikes, reducing risk exposure more effectively than simple rolling averages, which helps improve MDD and risk-adjusted returns.
2. **Shortened the final ranking EMA smoothing window to improve signal freshness.** — Reducing the EMA lookback from 5 to 3 bars decreases signal lag, directly addressing the high autocorrelation (0.919) and stagnation observed in the parent, allowing for faster response to new market information.
3. **Incorporate an Amihud liquidity interaction term into the mean-reversion component.** — Weighting the mean-reversion signal by liquidity intensity (Amihud) ensures the signal is stronger when price divergence occurs in more liquid, stable environments, reducing false signals from noise in illiquid names.

