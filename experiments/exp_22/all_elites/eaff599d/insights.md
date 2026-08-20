# Factor `eaff599d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e99a77d2`; explore=`a8dac2d4`; inspirations=`e72f7989`, `f78b3cbb`

## Why this mutation
The current factor suffers from high turnover and poor Martin ratios due to overly additive components. By transitioning to a volatility-adjusted, non-linear interaction signal and extending the decay window, we can dampen high-frequency noise and improve the consistency of the risk-adjusted returns.

## Insights used
- [strategy_mutation][harmful][high]: High factor_autocorr_raw (0.297) and high signal_turnover_ann (242.1) indicate excessive churning, eroding fitness via turnover_reg (0.605).
- [policy_bias][harmful][high]: The Martin ratio is negative (-4.265), suggesting that while the factor has positive net_pnl, it suffers from deep, persistent drawdowns.
- [strategy_mutation][beneficial][medium]: Use Rank-based interactions (e.g., RANK(A) * RANK(B)) to isolate non-linear alpha sources.

## Concrete changes from the parent
1. **Implemented non-linear rank-based interaction between microstructure and trend components.** — Moving from simple additive signals to multiplicative rank interactions helps isolate unique alpha sources and reduces noise sensitivity, which is crucial for improving the RankIC and reducing turnover.
2. **Increased signal decay windows to 120+ bars and replaced static Z-score clipping with soft-squashing.** — Extending the decay window directly addresses the high turnover (242.1) observed in lineage; soft-squashing ensures extreme performers are not discarded but weighted appropriately.

