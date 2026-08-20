# Factor `75aa5809` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`01b29d01`; explore=`50419b31`; inspirations=`a85a3af2`, `da8195dc`

## Why this mutation
I am replacing the high-churn 230-day correlation component with a lower-turnover, microstructure-informed VWAP-to-Close deviation metric to improve signal persistence and reduce the regularizer penalty. The new mechanism focuses on price-volume divergence, which addresses the harmful reliance on long-window correlation while keeping the signal aligned with recent price trends.

## Insights used
- [mechanism_design][harmful][high]: Current signal turnover (48.2) is high, incurring a 0.12 penalty. Reduce reliance on noise-heavy TS_CORR(230) and prioritize shorter, more robust windows or non-linear volume-price relations.
- [strategy_mutation][beneficial][high]: The short-term reversal (7-day) is mixed with a 230-day correlation. The long correlation window adds high turnover and slow adaptation. Replace the 230-window correlation with a faster microstructure-based flow metric.
- [new_mechanism][beneficial][high]: Introduce an overnight-gap component (open/close) or volume-weighted price deviation (vwap/close ratio). High turnover suggests price-volume interaction is more predictive than raw long-term correlations.

## Concrete changes from the parent
1. **Replaced the legacy 230-day autocorrelation term with a normalized VWAP-to-Close deviation metric, specifically using ZSCORE(close / vwap - 1) over a 20-day decay window.** — This change reduces signal noise by replacing an excessively long window with a focused, microstructure-consistent metric, which improves signal stability and reduces rank-turnover.

