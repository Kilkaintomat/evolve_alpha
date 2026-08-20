# Factor `742c3cb6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`55bc28fd`; explore=`2a91a6ad`; inspirations=`081dcb19`, `3311ee17`

## Why this mutation
The existing strategy demonstrates strong performance but suffers from a high turnover penalty. By increasing the decay period and refining the volatility gate to a non-linear responsive mechanism, we aim to stabilize signal persistence and lower transaction costs while preserving the effective microstructure-trend interaction.

## Insights used
- [strategy_mutation][beneficial][high]: Factor exhibits high turnover (182.9) and low autocorrelation (0.55), hurting net PnL. Increase decay periods in DECAYLINEAR and use longer-term SMA for vol_gate to stabilize the signal and reduce turnover regularizer penalty.
- [mechanism_discovery][beneficial][high]: The Parkinson volatility gate currently scales the signal linearly. Given the negative martin_recency (-2.691), consider a non-linear or threshold-based gate to penalize extreme high-volatility regimes more aggressively.

## Concrete changes from the parent
1. **Increased signal persistence by extending the DECAYLINEAR window from 60 to 120 bars.** — Extending the decay window directly addresses the excessive turnover (182.9) identified in the metrics, forcing the strategy to capture more persistent trends and reducing the turnover regularizer penalty per the strategy_mutation insight.
2. **Replaced the linear Parkinson volatility gate with a non-linear, sensitivity-adjusted inverse power function.** — By using 1 / (1 + RANK(parkinson)**2), high-volatility regimes are penalized more aggressively (non-linearly) than in the previous version, aligning with the discovery that a threshold-based or non-linear gate improves martin_recency.

