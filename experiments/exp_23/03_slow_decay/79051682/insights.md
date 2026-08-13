# Factor `79051682` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a32123a4`; explore=`ceae14c8`; inspirations=`d887e8f7`, `c962b132`

## Why this mutation
The factor suffers from high style correlation and inconsistent regime performance. I integrated a macro-regime filter using USDRUB trends to modulate signal strength and incorporated an Amihud-based liquidity penalty to improve microstructure robustness, aiming to improve Martin_recency and reduce style crowding.

## Insights used
- strategy_mutation
- behavioral_adjustment
- mechanism_expansion

## Concrete changes from the parent
1. **Integrated a macro-regime filter using a 252-day trend of USDRUB; this modulates the factor sign based on the broader FX regime to improve Martin_recency.** — High Martin_recency volatility suggests the factor performs inconsistently across regimes; a macro-context switch helps preserve PnL during market stress.
2. **Introduced an Amihud liquidity penalty (median absolute return / volume) to discount stocks with high transaction costs, improving microstructure efficiency.** — Current signals ignore transaction cost efficiency; penalizing illiquid names reduces the cost-drag on the long-only book, improving net PnL.

