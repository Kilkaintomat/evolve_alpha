# Factor `04c6c84b` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`173f890f`; explore=`93776dad`; inspirations=`d52a95af`, `57e0a781`

## Why this mutation
The current model suffers from high turnover and inconsistent risk management. This mutation stabilizes the signal by replacing raw turnover with Amihud illiquidity to better isolate institutional pressure and uses regime-aware volatility scaling to improve return consistency across cycles.

## Insights used
- The factor utilizes a complex blend of trend, microstructure, and volatility. The style_max_corr of 0.716 indicates significant overlap with canonical factors; prioritize new mechanisms over re-weighting existing components.
- Liquidity filter uses simple relative volume. Replace with Amihud illiquidity (abs(ret)/value) to better differentiate between institutional accumulation and retail retail churn, targeting a more robust liquidity signal.
- Martin_recency is -2.343, indicating poor performance consistency across time blocks. Introduce regime-switching logic conditioned on USDRUB or RUONIA trends to improve performance stability over cycle phases.

## Concrete changes from the parent
1. **Replaced simple volume-based liquidity filter with an Amihud illiquidity proxy.** — Amihud illiquidity (abs(ret) / value) is a superior measure of institutional liquidity; this change filters for stocks where price impact per unit of dollar volume is stable, reducing exposure to retail-driven churn.
2. **Introduced a macro-regime conditioning multiplier based on the USDRUB trend.** — By scaling the alpha by the sign of the 60-day USDRUB change, the model reduces exposure during currency-driven volatility regime shifts, directly addressing the poor Martin_recency reported in the parent.
3. **Increased beta-neutralization lookback window from 60 to 252 days.** — Short-window beta estimates are noisy and prone to frequent re-estimation churn; a longer window provides a more stable estimate of structural market sensitivity.

