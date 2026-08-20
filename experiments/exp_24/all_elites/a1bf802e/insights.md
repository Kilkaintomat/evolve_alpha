# Factor `a1bf802e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e647b158`; explore=`2b49ef61`; inspirations=`329ccc1c`, `2011a830`

## Why this mutation
This solution transitions from simple price-based mean reversion to a volume-conditioned microstructure mechanism. By integrating a Corwin-Schultz-inspired liquidity spread and USDRUB macro-conditioning, it reduces style correlation while lowering turnover through long-horizon EMA smoothing.

## Insights used
- [strategy_mutation][beneficial][high]
- [new_mechanism][beneficial][high]
- [policy_bias][neutral][medium]

## Concrete changes from the parent
1. **Replaced static OHLC mean-reversion with a liquidity-spread mechanism derived from daily high/low range and USDRUB macro-conditioning.** — Moving from pure price-based indicators to liquidity-modulated microstructure signals helps move away from momentum-crowded style space while better capturing structural frictions.
2. **Implemented a 120-bar EMA smoothing on the cross-sectional ranking to force lower annual turnover.** — High turnover was a primary drag on fitness; aggressive smoothing limits signal churn and forces the ranking to prioritize long-term, persistent trends over daily noise.

