# Factor `c1a777ee` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`083fe757`; explore=`9f51479c`; inspirations=`66b503d3`, `91deef92`

## Why this mutation
This model synthesizes microstructure anomalies (overnight gaps and VWAP-price divergence) with beta-neutralization to improve idiosyncratic alpha capture, while addressing high turnover by increasing the smoothing window and applying a more stable ZSCORE ranking.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Increased signal smoothing window from 15 bars to 60 bars using DECAYLINEAR to reduce signal churn.** — High annual turnover (157.4) was penalizing fitness; increasing the smoothing window stabilizes the alpha signal and reduces trading costs, which is crucial for persistence in this long-only book.
2. **Introduced a price-volume interaction term by normalizing the alpha signal with volume-weighted average price (VWAP) divergence.** — Incorporating institutional execution pressure (VWAP vs close) diversifies the signal from pure momentum, helping to reduce correlation with existing styles.

