# Factor `2b6d91ef` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`7a570f2c`; explore=`014ce496`; inspirations=`15b7dd49`, `e5cbf8cb`

## Why this mutation
I am combining the liquidity-adjustment mechanism of the first parent with the robust rank-based microstructure signal of the second parent to improve style diversification. By introducing an overnight gap component and volatility-based risk weighting, I expect to reduce style correlation with standard momentum while improving the information decay horizon and risk-adjusted returns.

## Insights used
- The factor currently uses ZSCORE, which is sensitive to outliers. Consider using RANK() as a more robust alternative to handle cross-sectional distribution spikes.
- Introduce overnight returns (open - SHIFT(close, 1)) as a distinct factor leg to contrast with the existing intraday (close - open) return, exploring the overnight anomaly.
- The factor lacks volatility weighting. Multiplying by 1/TS_STD(ret, 20) would improve the Martin ratio by penalizing high-volatility names that contribute to shallow drawdowns.

## Concrete changes from the parent
1. **Replaced ZSCORE with RANK to standardize cross-sectional signals and improve robustness against outliers.** — ZSCORE is sensitive to cross-sectional distribution spikes, which can cause extreme signal values during volatility events. RANK ensures a uniform distribution, making the factor more stable across different market regimes.
2. **Incorporated an overnight return component (open - close.shift(1)) alongside the intraday component.** — Overnight returns often exhibit different risk-premia and anomaly characteristics compared to intraday returns. Adding this leg captures an under-exploited alpha source, reducing style correlation with pure momentum.
3. **Applied inverse-volatility weighting using 1/TS_STD(ret, 20) to the composite signal.** — Volatility-weighting explicitly penalizes high-volatility, lower-quality names, which improves the Martin ratio by mitigating the impact of shallow drawdowns on the book selection.

