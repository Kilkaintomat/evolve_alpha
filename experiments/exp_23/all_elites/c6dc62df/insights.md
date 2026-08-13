# Factor `c6dc62df` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7d7e9a87`; explore=`59ea35d9`; inspirations=`d1e10707`, `bf6ef393`

## Why this mutation
This model blends the robust directional count logic of Parent 1 with the microstructure-aware price-volume interplay of Parent 2. By incorporating a volatility-weighted turnover signal and conditioning on the overnight gap, we aim to improve recency-weighted RankICIR while maintaining a lower signal turnover compared to pure momentum approaches.

## Insights used
- The factor is a slow-moving directional count (autocorr 0.98). Replace the raw directional count with a turnover-weighted version or volume-price interaction to improve responsiveness and reduce style correlation.
- Current implementation uses only raw close prices. Incorporate 'turnover' or 'vwap' to shift the mechanism towards microstructure flow, reducing overlap with standard momentum and style anchors.
- Combine the directional count with an overnight gap component (open/close ratio) to capture short-term microstructure noise not currently exploited by the 60-day trend.

## Concrete changes from the parent
1. **Integrated microstructure volume-price divergence into the directional trend count.** — By combining the slow-moving directional sentiment (up days vs down days) with a short-term volume-weighted price deviation, we anchor the trend-following component to liquidity-sensitive microstructure, diversifying the factor away from style-crowded momentum.
2. **Added overnight gap conditioning to the directional signal.** — Overnight gaps often represent information leakage; multiplying the directional trend by the overnight return helps refine signal precision, allowing the factor to distinguish between overnight sentiment shifts and intraday noise.

