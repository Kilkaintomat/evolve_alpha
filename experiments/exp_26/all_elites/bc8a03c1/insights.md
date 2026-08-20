# Factor `bc8a03c1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b46e361e`; explore=`557e9a8c`; inspirations=`9678f328`, `44fc947e`

## Why this mutation
Incorporate intraday microstructure alpha while reducing excessive stability-induced latency. Focusing on the 'pressure' component by decomposing it into intraday vs overnight dynamics addresses the under-optimized signal quality.

## Insights used
- turnover_optimization
- mechanism_innovation
- liquidity_tuning

## Concrete changes from the parent
1. **Introduced intraday/overnight decomposition in the microstructure pressure component.** — Splitting the VWAP divergence into intraday and overnight legs allows for cleaner capture of sentiment-driven microstructure noise, moving away from a single, aggregated pressure signal.
2. **Integrated an Amihud liquidity ratio based on turnover.** — Replacing volume-based Amihud with volume/shares-outstanding turnover improves robustness across different price regimes, ensuring the liquidity gate scales correctly with market capacity.
3. **Adjusted EMA smoothing window.** — Slightly reduced the smoothing window from 30 days to 20 days to improve responsiveness to market regimes, addressing the Martin_recency metric without significantly increasing turnover penalty.

