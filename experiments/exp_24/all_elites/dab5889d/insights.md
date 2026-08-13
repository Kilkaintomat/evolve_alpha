# Factor `dab5889d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b33ba2bc`; explore=`af7c81a8`; inspirations=`c9852d22`, `e82c018f`

## Why this mutation
This factor synthesizes a volume-weighted VWAP-price divergence mechanism with a liquidity-conditioned volatility filter, moving away from simple momentum clones. By normalizing the execution pressure against the daily price range and smoothing the result, we directly address the high-turnover and poor risk-adjusted performance of the parent momentum factors.

## Insights used
- turnover_optimization
- strategy_mutation
- new_mechanism

## Concrete changes from the parent
1. **Constructed a signal as the signed divergence of adj_close from vwap, normalized by a Parkinson-style daily range volatility.** — Using VWAP divergence captures institutional execution pressure rather than just raw price moves, addressing the momentum style saturation while providing a richer signal for cross-sectional ranking.
2. **Applied dynamic smoothing using DECAYLINEAR over a 60-bar window to reduce signal noise.** — Expanding the smoothing window directly targets the high turnover and low rank autocorrelation observed in the parent, reducing the fitness penalty associated with excessive trading.

