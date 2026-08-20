# Factor `ef55990d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`44fc947e`; explore=`557e9a8c`; inspirations=`9678f328`, `5b95acb5`

## Why this mutation
Increased signal responsiveness by reducing the EMA smoothing window and refined the volatility gating mechanism to be more robust to regime shifts. By incorporating an overnight gap signal, I introduced an under-exploited microstructure anomaly to capture overnight information diffusion.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_innovation

## Concrete changes from the parent
1. **Reduced EMA smoothing window from 30 to 15 bars.** — High autocorrelation (0.984) and previous high-window models resulted in lagging signals. Reducing the smoothing window increases signal responsiveness, which is expected to improve the recency-weighted metrics while balancing the turnover penalty.
2. **Introduced an overnight gap component.** — Capturing the overnight return (open/close_prev) provides an independent signal source that is not style-heavy, diversifying the factor and reducing its correlation with standard momentum/reversal styles.
3. **Simplified the volatility regime filter.** — Replaced the complex standard deviation of Parkinson volatility with a direct rolling range-based volatility measure to reduce look-ahead risks and improve signal stability during volatile regimes.

