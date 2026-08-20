# Factor `38f1218d` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`6b0a8eb3`; explore=`cd11ea1a`; inspirations=`f5cc5e9f`, `ef40657e`

## Why this mutation
I am introducing an overnight-intraday decomposition to capture distinct persistence patterns and replacing the global Parkinson penalty with a rank-based Z-score to mitigate outlier distortion. These changes address the identified signal crowding and Martin ratio instability while maintaining the structural integrity of the momentum backbone.

## Insights used
- new_mechanism (beneficial) (high): Introduce an overnight-intraday decomposition (open/close gaps).
- strategy_mutation (fragile) (medium): Apply this factor cross-sectionally as a Z-score rank to prevent extreme outliers from distorting the entire cross-section.

## Concrete changes from the parent
1. **Implemented an overnight-intraday gap decomposition using (open / shift(close, 1) - 1.0) and applied it as an alpha component.** — Overnight gaps and intraday returns carry different information decay profiles. Separating these allows the model to capture the overnight sentiment drift independently of the intraday microstructure.
2. **Converted the Parkinson range volatility multiplier into a cross-sectional Z-score penalty.** — Global multipliers can be dominated by extreme volatility spikes in specific names. Converting to a Z-score rank ensures that volatility-based penalties remain bounded and cross-sectionally relative.

