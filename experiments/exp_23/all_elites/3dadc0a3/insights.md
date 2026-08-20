# Factor `3dadc0a3` — how the LLM arrived at it

**Mutation archetype:** Hybrid: Guided Innovation

**Parents:** exploit=`10e6b45d`; explore=`4613c4ce`; inspirations=`daebda2b`, `fdc0d2b1`

## Why this mutation
I am combining the overnight-gap signal's tactical alpha with a volume-weighted Amihud liquidity interaction to improve the signal-to-noise ratio. By scaling the gap signal with a liquidity-based volatility measure, I expect to reduce noise during illiquid, high-volatility regimes and enhance the RankIC consistency observed in recent generations.

## Insights used
- [mechanism_expansion][beneficial][high]
- [policy_bias_optimization][harmful][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Integrated an Amihud-style liquidity scaling factor to filter the overnight gap signals; specifically, the gap signal is scaled by the inverse of the 20-day rolling Amihud ratio (turnover / abs(ret)).** — High Amihud values (low liquidity) often correspond to unreliable, noisy price gaps that inflate turnover. Scaling by liquidity helps prioritize high-conviction signals in deeper, more efficient markets, improving signal quality and reducing the influence of idiosyncratic microstructure noise.
2. **Replaced the binary market_trend condition with a continuous, decay-weighted market sentiment indicator; specifically using an EMA of market returns.** — Binary switches are fragile and prone to regime-boundary noise. A continuous sentiment measure allows the signal to modulate its intensity based on the strength of the market trend, improving overall consistency and reducing performance dispersion observed in Martin recency metrics.

