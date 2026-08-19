# Factor `cf3b6caa` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f409f5c4`; explore=`5d94029f`; inspirations=`82579af3`, `cee72b8c`

## Why this mutation
This model shifts from simple price-volume correlation to a microstructure-based microstructure spread signal (Corwin-Schultz proxy) to capture liquidity-driven reversals. It incorporates EMA-based smoothing to reduce signal turnover and improve persistence, addressing the high penalty observed in the parent programs.

## Insights used
- mechanism_expansion
- strategy_mutation
- threshold_tuning

## Concrete changes from the parent
1. **Implemented a Corwin-Schultz spread proxy using high/low price ratios.** — High/low price ratios capture intraday liquidity gaps and microstructure frictions, which are more persistent and informative than simple price-volume correlations.
2. **Applied an EMA smoothing layer to the resulting factor.** — EMA smoothing increases signal persistence (lower autocorrelation churn) and reduces the fitness penalty associated with excessive turnover.

