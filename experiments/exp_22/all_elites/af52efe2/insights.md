# Factor `af52efe2` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`d000a747`; explore=`5d9d61f4`; inspirations=`01817655`, `e80729ee`

## Why this mutation
The current mechanism is a naive price-rank clone which is highly correlated with momentum anchors (style_max_corr 0.925). I am replacing the singular price rank with a microstructure-heavy, multi-factor signal that incorporates VWAP deviation, gap-based overnight sentiment, and liquidity-spread proxies, which are distinct from the saturated momentum family.

## Insights used
- [strategy_mutation][harmful][high]: Current mechanism is a simple 60-day price rank, causing high style_max_corr (0.925) and near-clone rejection risk.
- [strategy_mutation][beneficial][high]: The factor relies on raw close prices. Incorporating volume-weighted average price (VWAP) or turnover-adjusted price distance would exploit microstructure information.
- [strategy_mutation][beneficial][medium]: Introduce overnight vs intraday decomposition by comparing (open/close) returns to the rank, targeting gap-based inefficiencies.

## Concrete changes from the parent
1. **Replaced simple price-level ranking with a multi-factor microstructure blend (VWAP deviation, overnight gap, and price-to-high distance).** — Moving away from simple price-rank momentum reduces style correlation and targets specific microstructure inefficiencies like mean reversion to vwap and overnight gap persistence.
2. **Implemented Corwin-Schultz-inspired liquidity proxy using rolling high/low ratios.** — Liquidity-based anomalies are distinct from standard momentum, helping to lower style_max_corr and providing a new alpha source.

