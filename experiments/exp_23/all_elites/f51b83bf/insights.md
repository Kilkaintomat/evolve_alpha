# Factor `f51b83bf` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`962ea109`; explore=`bb7e2cd9`; inspirations=`65992e8d`, `9356c710`

## Why this mutation
This model blends the successful volatility-scaled volume-price oscillator from the high-fitness parent with the liquidity-sensitive microstructure pressure insights identified in the exploration lineage. By incorporating beta-residualization and using turnover instead of raw volume, it focuses on stock-specific alpha while addressing the high turnover and negative beta-neutral performance issues of the parent.

## Insights used
- [strategy_mutation][beneficial][high]
- [beta_neutrality][harmful][high]
- [factor_logic][beneficial][medium]

## Concrete changes from the parent
1. **Introduced beta-residualization of daily returns to isolate idiosyncratic alpha from market exposure.** — Parent benchmarks showed negative beta-neutral performance (b2_net_pnl), meaning the factor was primarily capturing market drift; residualizing against the market return is essential for building a robust, non-correlated alpha component.
2. **Replaced volume-based inputs with turnover ratios (volume / shares outstanding) and integrated VWAP pressure.** — Raw volume is biased by market capitalization; using turnover normalizes liquidity signals across the universe, and combining this with price-vs-VWAP pressure helps identify microstructure-driven reversals.
3. **Implemented adaptive volatility scaling using 252-day trailing standard deviation instead of a short-lookback window.** — Longer-window volatility scaling prevents the signal from reacting excessively to ephemeral intraday noise, improving the stability of the ranking and reducing turnover.

