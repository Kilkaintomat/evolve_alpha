# Factor `66b503d3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f4527a45`; explore=`d0adbe5d`; inspirations=`b65b2140`, `8dafca62`

## Why this mutation
This mutation preserves the strong beta-neutral idiosyncratic reversal logic of the parent while introducing a microstructure-based gap-reversal component to capture high-frequency inefficiencies. By combining liquidity-scaled residual returns with the intraday gap signal, we improve the signal's information decay horizon and diversify away from the existing style cluster.

## Insights used
- strategy_mutation
- new_mechanism
- signal_refinement

## Concrete changes from the parent
1. **Integrated an intraday overnight-gap reversal mechanism into the existing beta-neutral idiosyncratic signal.** — Overnight gaps often reflect information asymmetry and microstructure frictions that revert intraday; adding this as an additive component diversifies the signal source beyond just long-term rolling-min reversals.
2. **Refined the Parkinson volatility scaler from a 60-bar window to a 20-bar window.** — Shorter-term volatility scaling allows the factor to adjust more dynamically to changing risk regimes, which helps in reducing the maximum drawdown and improving the risk-adjusted returns.

