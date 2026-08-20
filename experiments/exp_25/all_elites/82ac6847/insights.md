# Factor `82ac6847` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4fa38f87`; explore=`4cbfa016`; inspirations=`9752f129`, `ce4d1e5a`

## Why this mutation
This mutation preserves the microstructure mean-reversion core while introducing volume-based liquidity conditioning to differentiate from canonical styles, and replaces the brittle EMA with a more robust, shorter-horizon decay to improve signal capture.

## Insights used
- strategy_mutation
- threshold_tuning
- mechanism_expansion

## Concrete changes from the parent
1. **Incorporated a liquidity-adjusted volume component to the pricing pressure signal.** — By multiplying the price-to-VWAP pressure by the ratio of current volume to its rolling mean, we ensure the signal only triggers when liquidity conditions confirm the exhaustion, reducing false positives from quiet periods.
2. **Refined the smoothing mechanism from a 20-day EMA to a 10-day decay-linear window.** — The 20-day EMA was too lagging, causing signal degradation. A 10-day decay-linear filter captures faster microstructure reversals while maintaining sufficient persistence for the 10-top long-only book.

