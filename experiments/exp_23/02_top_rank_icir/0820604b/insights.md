# Factor `0820604b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5442f4cd`; explore=`f39c5d53`; inspirations=`9ac28948`, `1a81f1b3`

## Why this mutation
I am introducing a multi-scale reversal mechanism based on distance-to-high to complement the existing momentum signal, which addresses the lack of long-term mean reversion. I am also increasing the EMA smoothing window to 10 days to combat the high turnover penalty (0.28) while maintaining the structural improvements made in the parent.

## Insights used
- [turnover_optimization][beneficial][high]
- [new_mechanism][neutral][medium]

## Concrete changes from the parent
1. **Increased the final signal smoothing EMA window to 10 bars and applied a cross-sectional ZSCORE to the gap alpha component.** — High turnover is currently the primary drag on fitness (0.28 penalty). Moving from 3 to 10 bars reduces signal churn, while ZSCORING the gap alpha prevents outliers from destabilizing the rank-based signal.
2. **Integrated a 252-day mean-reversion component: (close / TS_MAX(high, 252) - 1.0).** — The current model relies heavily on momentum. Adding a long-term reversal component captures structural cycles and diversifies the style, as suggested by the lack of long-term mean reversion.

