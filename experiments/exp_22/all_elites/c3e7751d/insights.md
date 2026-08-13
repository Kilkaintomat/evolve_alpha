# Factor `c3e7751d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5c9da624`; explore=`1437b029`; inspirations=`a95cbf3b`, `79ab49bb`

## Why this mutation
The current factor suffers from momentum saturation and an overly rigid decay. I introduced a cross-sectional interaction between macro (USDRUB) and market beta to differentiate from momentum, and replaced the rigid scalar weights with a ZSCORE-based reweighting to adapt to cross-sectional volatility, while shortening the decay to 10 days to capture faster microstructure shifts.

## Insights used
- [strategy_mutation] (harmful) (high): The factor relies on 0.4 * RANK(ret), which is a momentum clone.
- [parameter_optimization] (rigid) (medium): Reduce the DECAYLINEAR window from 20 to 10 to improve recency-weighted RankICIR.
- [mechanism_expansion] (beneficial) (medium): Extend the Amihud liquidity shock by adding a measure of VWAP-to-close deviation.

## Concrete changes from the parent
1. **Replaced simple momentum (RANK(ret)) with a beta-neutral macro interaction involving USDRUB trends.** — This reduces style crowding and momentum saturation by forcing the signal to depend on the interaction between market beta and macro regimes, which is less common in the existing library.
2. **Implemented ZSCORE-based cross-sectional weighting for signal components.** — Fixed scalar weights are often suboptimal due to varying component volatilities; using ZSCOREs ensures each sub-signal contributes to the ensemble based on its relative rank dispersion rather than absolute magnitude.
3. **Reduced smoothing window (DECAYLINEAR) from 20 to 10 and added VWAP-to-close deviation to the liquidity shock.** — Reducing decay allows for faster adaptation to regime shifts, while adding the intraday execution pressure signal (VWAP deviation) captures institutional footprint not present in the original design.

