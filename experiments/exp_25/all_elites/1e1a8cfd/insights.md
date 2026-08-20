# Factor `1e1a8cfd` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`96cd7f30`; explore=`80db5413`; inspirations=`9d3a1c6f`, `67fb8e92`

## Why this mutation
The original factor was style-crowded as a momentum/volatility clone. I re-engineered the mechanism to isolate microstructure frictions using Amihud liquidity and overnight gaps, while neutralizing market-wide exposure. This breaks the style bottleneck and targets unique alpha sources.

## Insights used
- [strategy_mutation][harmful][high]: The model has high style_max_corr (0.962), indicating it is a clone of existing momentum/volatility factors, leading to poor fitness despite decent IC. Replace the mechanism entirely to reduce style crowding.
- [strategy_mutation][beneficial][high]: The Parkinson volatility component is used as a denominator. Incorporate a rolling Amihud liquidity measure or Corwin-Schultz spread instead to capture microstructure frictions, diversifying from standard momentum/volatililty factors.
- [matrix_reinitialization][fragile][high]: The current alpha combines price momentum and Parkinson volatility; both are highly correlated with existing momentum libraries. Shift focus to overnight/intraday gaps (open/close) to exploit a unique microstructure anomaly.

## Concrete changes from the parent
1. **Replaced Parkinson volatility with an Amihud liquidity-based friction metric.** — Parkinson volatility is a proxy for momentum, leading to style-crowding. Amihud captures liquidity-driven microstructure frictions that are less correlated with standard momentum, improving style_max_corr and diversifying the alpha source.
2. **Integrated an overnight gap signal into the core alpha mechanism.** — Overnight gaps (Open/Close) exploit specific liquidity-filling patterns distinct from intraday trends, shifting the mechanism away from momentum and toward microstructure mean-reversion.

