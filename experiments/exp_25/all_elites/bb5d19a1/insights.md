# Factor `bb5d19a1` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`014ce496`; explore=`15b7dd49`; inspirations=`15949548`, `e0af473d`

## Why this mutation
I have integrated an overnight return leg to capture distinct microstructure patterns while incorporating a volatility-based scaling mechanism to improve signal consistency. This diversification addresses the high style correlation and excessive turnover identified in the lineage, leveraging both momentum and liquidity-aware mechanisms to enhance the Martin ratio.

## Insights used
- feature_engineering
- risk_management
- strategy_mutation

## Concrete changes from the parent
1. **Added an overnight return component (open - shift(close, 1)) to the composite signal.** — Overnight returns often contain distinct information from intraday returns; adding this component explores the overnight anomaly and helps differentiate the factor from simple daily momentum.
2. **Implemented volatility-based scaling using the inverse of a 20-bar rolling standard deviation.** — Scaling by inverse volatility reduces the influence of stocks with excessive idiosyncratic variance, which helps keep trade sizes stable and improves the Martin ratio by minimizing the impact of volatile drawdowns.
3. **Changed signal processing from a simple linear combination to a volatility-scaled rank-based composite.** — By normalizing components via ZSCORE before aggregation and then scaling by volatility, the signal becomes more robust to cross-sectional distribution spikes, which improves rank stability and reduces turnover.

