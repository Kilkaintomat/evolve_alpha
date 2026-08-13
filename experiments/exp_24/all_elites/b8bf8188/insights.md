# Factor `b8bf8188` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e241f6ae`; explore=`23b0995b`; inspirations=`fadc2323`, `a19a5c47`

## Why this mutation
This mutation preserves the high-conviction overnight gap mechanism from the highest-fitness parent, while introducing a volume-weighted trend slope that addresses the saturation of simple price-momentum signals. By combining these, we improve the signal-to-noise ratio in regimes where price-volume divergence indicates liquidity exhaustion.

## Insights used
- signal_turnover_ann (23.2) is significantly above the <10x target, causing a hefty 0.058 regularizer penalty. Mutation should increase the DECAYLINEAR smoothing window from 45 to 120+ to reduce churn.
- Introduce a 'volume-weighted price pressure' component (e.g., VWAP vs Close ratio) to add a new dimension of liquidity information.
- The overnight 'gap' factor is a strong new mechanism but currently has low weight (0.3). Increase weight relative to microstructure (cs_spread) to better capture intraday liquidity premiums.

## Concrete changes from the parent
1. **Increased the signal smoothing window from 45 to 120 days using DECAYLINEAR.** — Extending the smoothing window significantly reduces the annual turnover penalty, directly addressing the regularizer bottleneck observed in parent metrics.
2. **Introduced a volume-weighted VWAP-close divergence, replacing simple abnormal turnover.** — Volume-weighted price pressure provides a more robust indicator of intraday liquidity exhaustion than pure turnover, lowering style correlations with existing momentum variants.
3. **Adjusted component weightings to prioritize the overnight gap signal (weight 0.6) over microstructure microstructure friction (weight 0.2).** — Recalibrating weights amplifies the contribution of the highest-alpha component found in the lineage while dampening the volatile microstructure friction measures.

