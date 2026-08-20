# Factor `520ce496` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d6a9c5f3`; explore=`376be22a`; inspirations=`1ba3e7c6`, `fef4f9b8`

## Why this mutation
This mutation preserves the structural path-quality and microstructure components of the parent while introducing a regime-aware volume-price flow indicator to reduce style crowding and improve consistency. By replacing the static Parkinson denominator with a relative volume-price range and adding an intraday microstructure term, the factor becomes more adaptive to market liquidity conditions.

## Insights used
- strategy_mutation
- mechanism_expansion
- policy_bias_optimization

## Concrete changes from the parent
1. **Replaced the static Parkinson volatility denominator with a relative volume-price range metric (high-low)/vwap.** — Normalizing price spikes by actual trading activity (vwap) provides a better context for price range data, reducing the impact of low-liquidity price noise on the cross-sectional ranking.
2. **Integrated an intraday momentum component (close - vwap).** — Capturing the gap between the close and the vwap identifies intraday trend exhaustion or momentum, adding a microstructure dimension not covered by the existing price-based path quality signals.

