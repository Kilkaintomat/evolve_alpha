# Factor `f16c1141` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`f0623c6c`; explore=`05e6332a`; inspirations=`d7b8784c`, `c09ca2de`

## Why this mutation
The parent factor's high churn and noise (signal_turnover_ann=204.5) are the primary fitness drains; I am implementing EMA smoothing and volatility-based scaling to stabilize the ranking, alongside beta-neutralization to improve the RankIC. These refinements directly address the documented harmful insights and capitalize on the beneficial strategy mutations suggested.

## Insights used
- The current factor uses a 3-bar window for correlation and sum, resulting in high churn (autocorr 0.902). Increasing windows to 10-20 bars will stabilize the signal and reduce turnover costs.
- Signal turnover is excessive (96.0). Use DECAYLINEAR or EMA on the final ranking to smooth the transitions and lower the turnover penalty which currently drains 0.240 fitness points.
- Net PnL is positive, but Sharpe is low (0.502). The factor lacks beta-residual strength. Incorporate REGBETA(ret, mkt_ret, 252) to neutralize market exposure at the alpha level.

## Concrete changes from the parent
1. **Extended lookback windows for cross-sectional components and applied exponential moving average (EMA) smoothing to the final alpha.** — Increasing the window size from 3 to 15 bars reduces signal noise, while EMA smoothing (window 10) directly lowers the turnover penalty, which was identified as a major fitness constraint.
2. **Integrated market-residual return calculation using REGBETA(252).** — Neutralizing beta exposure shifts the focus to idiosyncratic alpha, improving the RankIC and Sharpe ratio by removing market-driven noise from the stock-specific return signals.

