# Factor `e4ce2a54` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b56c414b`; explore=`8686e5da`; inspirations=`81ec65e2`, `5435b286`

## Why this mutation
This model addresses high turnover and suboptimal signal decay by replacing additive aggregations with a non-linear rank-based interaction. It incorporates liquidity-conditioned microstructure features to improve beta-neutral book performance while simultaneously dampening volatility-induced noise.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [mechanism_exploration]

## Concrete changes from the parent
1. **Implemented non-linear signal interaction using rank multiplication instead of additive Z-score summation.** — Additive aggregations often dilute signal conviction; multiplying ranked components (gap signal and drift) forces high-conviction signals to the tails, improving discrimination in the beta-neutral projection.
2. **Introduced a liquidity-beta interaction term replacing static Amihud proxies.** — Calculating the correlation between individual stock volume and market-wide volume shocks captures microstructure frictions more dynamically than static turnover ratios, directly addressing the need for robust alpha sources.
3. **Adjusted the smoothing horizon by shifting from a rigid 40-bar EMA to a 20-bar DECAYLINEAR.** — Shortening the smoothing window aligns better with the observed information decay (16-34 bar range), reducing turnover penalties while preserving responsiveness for the t+1 execution lag.

