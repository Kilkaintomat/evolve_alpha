# Factor `0dadda3e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`963d7276`; explore=`32f8bc63`; inspirations=`4823b4ba`, `3fe097a8`

## Why this mutation
The current microstructure-heavy factor suffers from high turnover and low information decay. I am introducing a longer-term trend-following component (20-day ROC) to balance the short-term reversal, and integrating a volatility-scaled overnight gap to address information diffusion, while utilizing a longer smoothing window to satisfy turnover regularizer constraints.

## Insights used
- [turnover_regularization][harmful][high]
- [signal_mechanics][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Incorporated a long-term trend component (20-day ROC) to complement the short-term microstructure signals.** — Adding a trend component improves the RankIC by allowing the factor to participate in persistent moves, moving beyond pure mean-reversion which was struggling in beta-neutral contexts.
2. **Extended the DECAYLINEAR smoothing window from 5 to 25.** — Increasing the lookback window directly optimizes for the turnover regularizer, reducing noise and churn to improve the overall fitness which was penalized by the 129.4 turnover rate.
3. **Integrated a volatility-scaled overnight gap component derived from Open and Previous Close.** — Overnight gaps provide informational signal independent of intraday microstructure frictions, diversifying the source of alpha as suggested by successful lineage patterns.

