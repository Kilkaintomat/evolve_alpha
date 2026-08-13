# Factor `bb5231d1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c60b8228`; explore=`ae3b3b6a`; inspirations=`6b0a8eb3`, `e7ca59a4`

## Why this mutation
This mutation preserves the momentum core while introducing a robust, turnover-conscious mechanism. By replacing the noisy short-term EMA/gap signal with a longer-term decay filter and Z-score normalization of liquidity shocks, we directly address the high turnover penalty and fitness decay observed in recent lineages.

## Insights used
- Turnover is 116.6, reducing fitness by 0.291. The EMA(3) and 40-day momentum are too noisy. Shift to longer-term decay or replace smoothing with a slower trend filter.
- Introduce a cross-sectional lead-lag mechanism using LAGGED market return correlations or Brent/FX beta sensitivity, as the current momentum/reversal mix is moderately correlated (0.6) with existing style anchors.
- The 60-bar beta estimation window is slow. Reduce to 40 or use a weighted regression (DECAYLINEAR) to better capture regime shifts in market sensitivity.

## Concrete changes from the parent
1. **Replaced short-term smoothing with a longer decay trend filter and normalized liquidity conviction.** — High turnover was the primary drag on fitness. Switching from a 3-day EMA to a 60-day DECAYLINEAR filter stabilizes the signal, ensuring it survives the execution lag and reduces transaction costs.
2. **Introduced a cross-sectional lead-lag factor based on lagged market sensitivity.** — Integrating a lagged market correlation term differentiates the signal from pure momentum, lowering style correlation and providing a new source of predictive edge.

