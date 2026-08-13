# Factor `1e53b077` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`90e9050d`; explore=`8d378185`; inspirations=`b835550b`, `e6a2a78b`

## Why this mutation
I have shifted the mechanism from a simple correlation of volume/price to a microstructure-informed model using the Corwin-Schultz spread proxy, which better captures liquidity-constrained price dynamics. By combining this with the previous insight of volume-relative normalization and applying a more robust decay window, I expect to mitigate the high turnover while improving signal persistence and IC.

## Insights used
- High factor_autocorr_raw (0.974) indicates excessive inertia. The factor is too slow, leading to a high turnover regularizer (0.094) penalty. Reduce DECAYLINEAR windows or incorporate faster intraday signals.
- Introduce a new mechanism based on microstructure, such as the Corwin-Schultz spread (high/low price ratio) or volume-weighted average price (VWAP) deviation, to improve IC beyond pure price-based momentum.

## Concrete changes from the parent
1. **Integrated a microstructure spread proxy using the Corwin-Schultz (log-high/low squared) pattern.** — This provides a direct measure of liquidity-related friction, acting as a structural predictor for price reversals which helps bypass the limitations of pure price-volume interaction.
2. **Adjusted the DECAYLINEAR window from 5 to 15 bars.** — The previous 5-bar window was overly reactive and generated excessive turnover; 15 bars provides a better balance between signal persistence and reducing regularizer costs.

