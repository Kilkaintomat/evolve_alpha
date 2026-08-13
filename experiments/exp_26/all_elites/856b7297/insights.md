# Factor `856b7297` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`487d579e`; explore=`543d3c15`; inspirations=`3a45e369`, `5200a996`

## Why this mutation
The current model suffers from style crowding (style_max_corr 0.949) and high signal turnover. To address this, I am introducing a non-momentum mechanism using overnight returns and rank-based liquidity filtering to decorrelate from standard momentum, while applying decay-based smoothing to reduce turnover.

## Insights used
- style_convergence
- turnover_optimization
- mechanism_diversification

## Concrete changes from the parent
1. **Integrated an overnight gap return component (Open / Prev Close - 1) into the factor calculation.** — Overnight returns capture microstructure biases and overnight risk premiums separate from intraday momentum, diversifying the alpha mechanism and lowering correlation with standard momentum factors.
2. **Replaced raw illiquidity ratios with rank-based transformations (RANK(illiquidity)).** — Rank-based transformations mitigate the impact of extreme outliers in value and turnover, ensuring the factor distribution remains robust and stable across different liquidity regimes.
3. **Applied decay-based smoothing (DECAYLINEAR) to the final combined signal.** — Decay-based smoothing increases rank autocorrelation, which effectively lowers the annual gross turnover, reducing the turnover regularizer drag on total net fitness.

