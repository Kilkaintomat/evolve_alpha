# Factor `af52eb83` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`eba40f2d`; explore=`789d4dd6`; inspirations=`81ec65e2`, `adaa1d67`

## Why this mutation
The current factor suffers from high signal turnover due to overly sensitive microstructure components (EMA 10) and lack of residualization. I am replacing the microstructure components with a lower-churn, residualized trend-following mechanism that utilizes a longer-term EMA to stabilize the signal and improve the Martin ratio.

## Insights used
- Factor is highly autocorrelated (0.997) and style-correlated (0.716). It behaves like a slow momentum variant. Switch to a microstructure-based mechanism like intraday gap-behavior or range-volatility to reduce style_max_corr.
- The factor relies on raw price returns. Since the harness evaluates beta-neutral books, introduce a explicit residualization step (subtracting REGBETA(ret, mkt_ret, 250)) inside the entrypoint to improve the ranking's neutral-beta performance.
- The Martin ratio is low (-3.173) despite positive net PnL (7.02). The factor delivers profit with inconsistent drawdowns. Introduce a volatility-scaling term (e.g., divide by TS_STD) to stabilize the return series.

## Concrete changes from the parent
1. **Introduced explicit beta-residualization of daily returns using a 250-day rolling window OLS (REGBETA).** — Since the harness evaluates the beta-neutral book, residualizing the returns before ranking ensures the alpha is driven by stock-specific information rather than market beta exposure.
2. **Implemented volatility scaling by dividing the signal by a 60-day trailing standard deviation (TS_STD).** — Normalizing by volatility dampens the impact of extreme price regimes and stabilizes the return series, which should improve the Martin ratio and reduce inconsistent drawdowns.
3. **Increased the EMA smoothing window for the final signal from 40 to 90.** — Lengthening the EMA horizon reduces signal sensitivity to day-to-day noise, lowering the annual signal turnover (which is currently high and penalized) and increasing the signal persistence.

