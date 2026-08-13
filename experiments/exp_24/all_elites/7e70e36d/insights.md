# Factor `7e70e36d` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`699b8d04`; explore=`658445df`; inspirations=`36fa4cd4`, `4c9321b0`

## Why this mutation
I am combining the liquidity-driven microstructure components from the lineage with a new calendar-seasonality anomaly to diversify the alpha source. I also implemented a sigmoid-based regime mask and a rank-transformed liquidity interaction to improve signal stability and reduce the high turnover historically seen in these families.

## Insights used
- [turnover_optimization][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [mechanism_search][neutral][high]

## Concrete changes from the parent
1. **Replaced the linear regime mask with a sigmoid-based market momentum filter; specifically used tanh(10 * mkt_mom) to create a smooth, bounded transition between regimes.** — Linear multipliers often over-dampen in neutral regimes, leading to signal instability. A sigmoid ensures the filter saturates at extremes while remaining responsive near the threshold, improving robustness.
2. **Introduced a cross-sectional rank-based interaction for the liquidity factor by applying RANK() to the Amihud component before multiplying it with the spread proxy.** — Amihud values are often skewed by outliers. Ranking them first standardizes the input and prevents extreme illiquidity spikes from disproportionately distorting the liquidity signal, thereby reducing unnecessary turnover.
3. **Integrated a calendar seasonality component using the month-start anomaly (day-of-month == 1) to provide an orthogonal alpha source.** — Existing factors are heavily anchored to volatility and liquidity styles. Adding a calendar-based signal introduces an independent source of information that works well with mean-reversion and momentum components.

