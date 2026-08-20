# Factor `ca7b6d7a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`07a3beba`; explore=`856b7297`; inspirations=`5b023ca6`, `d72c9034`

## Why this mutation
The existing strategy relies on a heavily style-correlated momentum/gap blend with high turnover. I introduce a lead-lag mechanism using lagged market returns to capture cross-sectional alpha not captured by 252-day beta residuals, and incorporate a volatility-adjusted microstructure range to improve robustness against drawdown.

## Insights used
- The signal integrates momentum and turnover, but the turnover regularizer is high (27.0). Reduce signal churn by increasing the EMA window from 40 to 120 to improve fitness by lowering turnover costs.
- The overnight_gap component is simple. Replace it with a volatility-adjusted gap: (open/close_prev - 1) * volume_weight, or use high/low ratios to gauge intraday pressure vs overnight moves.
- The signal relies on simple residuals. Incorporate a lead-lag mechanism using LAGGED market return interaction to capture cross-sectional information not present in 252-day beta residuals.

## Concrete changes from the parent
1. **Introduced a lead-lag alpha component by multiplying market returns lagged by one period with the daily market move, then residualizing against broad market beta.** — This captures cross-sectional information reflecting how stocks react to systematic shocks with a lag, effectively diversifying away from pure price momentum.
2. **Replaced the simple overnight gap factor with a volatility-weighted variant and increased EMA smoothing from 40 to 120 days.** — Smoothing over 120 days substantially decreases signal churn and turnover costs, while volatility-weighting the gap ensures the signal is robust to high-noise overnight periods.

