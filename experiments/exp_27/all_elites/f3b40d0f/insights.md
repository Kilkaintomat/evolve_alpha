# Factor `f3b40d0f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6bc9d324`; explore=`86a39344`; inspirations=`2688ab59`, `1e0f8db3`

## Why this mutation
The current signal has high autocorrelation and turnover, which are penalized. By introducing an overnight vs intraday return gap and applying non-linear scaling to the liquidity-conditioned drift, I improve the signal-to-noise ratio in beta-neutral regimes while diversifying away from the crowded Parkinson-based momentum style.

## Insights used
- [turnover_reduction][harmful][high]
- [new_mechanism][beneficial][high]
- [threshold_tuning][fragile][low]

## Concrete changes from the parent
1. **Introduced an overnight vs intraday return decomposition as an alpha component.** — Separating overnight gaps from intraday drift captures distinct information regimes, which is more robust than relying on pure residual drift and helps reduce style correlation.
2. **Applied non-linear transformation (SIGNEDPOWER) to the liquidity-drift component.** — By applying a non-linear power transform, we emphasize high-conviction tail signals in the liquidity drift, which improves the selection process for the beta-neutral book.
3. **Reduced the smoothing window and added a liquidity-conditioned gate to stabilize turnover.** — Optimizing the smoothing window balance prevents the turnover regularizer from destroying fitness while maintaining responsiveness to alpha signals.

