# Factor `c896af7c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c5f7696d`; explore=`ebb5952d`; inspirations=`12539f1a`, `f86d30be`

## Why this mutation
I am integrating a long-term (126-bar) momentum component to complement the short-term signal and stabilize autocorrelation, while simultaneously increasing EMA smoothing to 12 bars to reduce signal turnover and address the erosion caused by recent high churn. This dual-horizon momentum approach targets the identified weakness in regime-persistence and turnover efficiency.

## Insights used
- The Martin ratio (-3.756) indicates inconsistent performance across time blocks despite high net PnL (13.19). Introduce a time-decaying regime factor to normalize signals based on trailing 126-bar Sharpe or volatility regimes.
- Signal turnover (79.8) is high, significantly eroding fitness via the 0.0025 penalty. Increase EMA smoothing from 5 to 10-15 bars to stabilize rank order and reduce turnover regularizer penalty.
- The residual momentum uses a 60-bar window. Adding a secondary, slower 126-bar window signal would likely reduce autocorrelation (0.875) and improve ICIR (0.236) through multi-horizon ensemble techniques.

## Concrete changes from the parent
1. **Implemented multi-horizon residual momentum by blending 60-day and 126-day decaylinear signals.** — Adding a slower momentum horizon improves signal persistence and reduces rank autocorrelation, helping to stabilize the factor across different market phases.
2. **Increased the final smoothing EMA window from 5 to 12 bars.** — Higher smoothing reduces high-frequency noise and lowers annual turnover, directly improving the turnover-regularized fitness metric.

