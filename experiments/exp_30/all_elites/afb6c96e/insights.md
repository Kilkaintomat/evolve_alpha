# Factor `afb6c96e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`130b06e1`; explore=`f409f5c4`; inspirations=`82579af3`, `769bd7b3`

## Why this mutation
The new factor leverages the price-volume interplay by measuring the relative deviation of the close price from the VWAP, conditioned by volatility to manage noise and turnover. This replaces the high-churn moving average signal with a more stable, liquidity-sensitive metric, incorporating beta-neutralization via IMOEX residualization to address the poor net-pnl of the parents.

## Insights used
- turnover_reduction
- mechanism_shift
- strategy_mutation

## Concrete changes from the parent
1. **Replaced simple momentum with a price-volume interplay mechanism (Close/VWAP ratio) and applied Z-score normalization per cross-section.** — Moving from price-level momentum to liquidity-informed price pressure (Close vs VWAP) captures intraday reversal anomalies which are more persistent and less prone to the high-churn problems of simple SMA cross-overs.
2. **Integrated market-wide context using REGBETA for beta-residualization to isolate idiosyncratic alpha.** — The parents failed to isolate stock-specific alpha, leading to negative beta-neutral book performance. Residualizing against the IMOEX market return explicitly corrects this sensitivity.

