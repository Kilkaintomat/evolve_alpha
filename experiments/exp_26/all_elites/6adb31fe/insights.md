# Factor `6adb31fe` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`41b2adb7`; explore=`76e1a172`; inspirations=`bee5edcc`, `33439000`

## Why this mutation
This model balances the high-conviction momentum identified in successful precursors with a robust liquidity-filtered microstructure signal. By smoothing the high-churn inputs with adaptive EMA windows and applying a cross-sectional volume-rank filter to the mean-reversion component, we stabilize the signal turnover and improve the beta-neutral book's risk-adjusted returns.

## Insights used
- The signal turnover (206.8) is excessively high, causing significant turnover regularizer costs (0.517). Use stronger smoothing (EMA windows > 120) or rank-based signal decay to stabilize allocations.
- The pressure signal (close/vwap - 1) is a strong mean-reversion driver. Since the overall fitness is negative due to turnover, cap this signal by the cross-sectional rank of volume to focus on high-liquidity mean reversion.
- The overnight gap signal uses a 90-day EMA. The low ic_decay_horizon (2.5) indicates rapid decay. Experiment with a multi-factor combination of 5-day and 20-day EMA components to capture both short and medium-term persistence.

## Concrete changes from the parent
1. **Implemented multi-scale temporal decay for the overnight gap signal; specifically blended 5-day and 20-day EMA components.** — This reduces the reliance on a single, potentially unstable horizon, smoothing out the signal and preventing the rapid decay observed in previous iterations.
2. **Capped the mean-reversion (close/vwap) pressure signal using the cross-sectional rank of daily volume.** — By forcing the mean-reversion component to be liquidity-weighted, we ensure the factor focuses on names with institutional capacity, reducing turnover in illiquid names that cause high execution costs.
3. **Increased the smoothing EMA window for microstructure friction and gap signals to 120 days.** — A longer window effectively suppresses the high-frequency noise that led to the 200+ annual turnover rate in previous lineage, improving the turnover regularizer score.

