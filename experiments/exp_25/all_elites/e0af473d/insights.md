# Factor `e0af473d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`32f7d33e`; explore=`e2d4d08a`; inspirations=`1b347e06`, `e44ff79b`

## Why this mutation
I combined microstructure pressure (price-VWAP divergence) with a macro-contextual filter and beta-neutralization to improve RankIC and reduce style crowding. The mechanism introduces regime-dependent volatility scaling to stabilize the ranking, aiming for a more robust alpha signal compared to the parent candidates.

## Insights used
- mechanism_expansion: Current mechanism relies on instantaneous price-volume cross-products. Introduce microstructure-based features like the Amihud illiquidity proxy or range-based volatility to capture systematic frictions.
- strategy_mutation: The signal lacks macro-contextual conditioning. Integrate correlation with Brent or USDRUB changes to capture regime-specific cross-sectional tilts.
- strategy_mutation: Target market-neutrality explicitly by residualizing against market returns using REGBETA subtraction.

## Concrete changes from the parent
1. **Integrated market-neutralization using REGBETA on trailing 60-bar returns.** — Residualizing returns against market movements removes directional bias, which directly addresses the poor beta-neutral book performance observed in lineage.
2. **Added macro-contextual weighting using USDRUB price trends.** — Conditioning on macro variables like FX trends allows the factor to detect regime-specific alpha, helping differentiate it from standard momentum clones.
3. **Implemented adaptive volatility scaling for the pressure signal.** — Normalizing by rolling standard deviation filters out noise during high-volatility events, preventing the signal from being dominated by transient microstructure spikes.

