# Factor `df835657` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`118ecb48`; explore=`e0af1d09`; inspirations=`4070d689`, `082c4e4c`

## Why this mutation
I introduced a 60-day EMA-based Parkinson volatility dampener to improve drawdown stability and replaced the overnight gap with a VWAP-deviation momentum signal to reduce high-frequency noise and execution costs. The addition of a cross-sectional lead-lag term using lagged market returns provides macro-structural context to improve RankICIR recency while keeping turnover manageable through DECAYLINEAR smoothing.

## Insights used
- The factor_autocorr_raw is 0.972, indicating excessive persistence that inflates turnover costs. The DECAYLINEAR(10) is insufficient; replace with a shorter window or incorporate a non-linear term to increase signal churn.
- The Martin ratio (-2.778) is poor, indicating inconsistent performance over time. The vol_dampener using 20-day mean range is too reactive. Replace with a 60-day EMA to better capture structural volatility regimes.
- The gap component (overnight) is likely too fast for the 3bp execution cost. Shift toward a longer-term intraday signal by using VWAP vs Closing price deviation instead of current raw open/close gap.

## Concrete changes from the parent
1. **Shifted from a short-term overnight gap to a VWAP-to-price deviation signal.** — High-frequency signals often suffer from 3bp execution costs; moving to a VWAP-based deviation captures intraday microstructure more sustainably.
2. **Replaced 20-day mean range volatility with 60-day EMA damping.** — A structural volatility regime filter reduces signal sensitivity to transitory noise, improving drawdown stability and the consistency of the Martin ratio.
3. **Introduced a lead-lag term using lagged market returns.** — Capturing macro-shock delays helps decouple the signal from standard momentum styles and improves responsiveness to regime shifts.

