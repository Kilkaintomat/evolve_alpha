# Factor `5cb5a98f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`81ec65e2`; explore=`86a39344`; inspirations=`2688ab59`, `761389d7`

## Why this mutation
I introduced an overnight vs intraday decomposition to break momentum correlations and applied non-linear scaling to residual returns to focus on tail anomalies. The mechanism leverages price-volume interaction through liquidity-conditioned drift, and I used a shorter-term range volatility normalized by a long-term trend to improve Martin ratio stability.

## Insights used
- [new_mechanism] Overnight vs intraday decomposition
- [strategy_mutation] Use non-linear sensitivity (SIGNEDPOWER) for residual drift
- [mechanism_design] Parkinson range volatility normalization

## Concrete changes from the parent
1. **Decomposed returns into overnight (Open/PrevClose) and intraday (Close/Open) components to capture distinct regimes.** — Overnight and intraday returns carry different information flows and risk profiles; separating them avoids mixing disparate signals in a single momentum-based drift.
2. **Replaced linear residual drift rank with SIGNEDPOWER(RANK(residual), 2) to emphasize extreme tail performance.** — Residual drift contains information in extreme moves; non-linear scaling focuses the ranking on the most significant idiosyncratic events, which are more persistent than moderate daily noise.
3. **Implemented volatility scaling using a ratio of short-term (20-day) to long-term (60-day) Parkinson range volatility.** — A ratio-based volatility normalization is more robust to regime shifts than absolute volatility, ensuring the factor adapts to changing market conditions.

