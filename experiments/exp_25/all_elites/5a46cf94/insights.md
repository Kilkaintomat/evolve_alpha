# Factor `5a46cf94` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`875aa3a7`; explore=`e2d4d08a`; inspirations=`a701c9bd`, `13fd886f`

## Why this mutation
I am introducing an overnight drift component and enhancing the macro-regime conditioning by using the correlation between the target and the USDRUB exchange rate to weight the signal. This targets the underperformance of the original high-turnover microstructure-only approach by broadening the alpha signal to include macro-context while leveraging DECAYLINEAR to improve persistence and reduce churn.

## Insights used
- Introduce overnight drift (log(open/close_prev)) as an additional alpha component.
- The signal lacks macro-contextual conditioning. Integrate correlation with Brent or USDRUB changes to capture regime-specific cross-sectional tilts.
- Current signal (close/vwap) captures intraday pressure but turnover is too high (108.4). Introduce a decay-weighted momentum filter or combine with lower-turnover signals to improve fitness.

## Concrete changes from the parent
1. **Introduced an overnight drift component (log(open/close_prev)) to capture market opening anomalies.** — Overnight drift is a distinct source of alpha in the MOEX environment, reducing reliance on single-day intraday price-VWAP pressure and diversifying the factor's information source.
2. **Multiplied the intraday pressure signal by the 60-day correlation coefficient between the stock's return and USDRUB changes.** — This macro-conditioning modulates the intraday signal based on the stock's sensitivity to currency shocks, filtering out noise in regimes where macro-factors are not the primary driver of idiosyncratic return.
3. **Replaced the 10-bar EMA with a 60-bar DECAYLINEAR window for signal smoothing.** — The 60-bar window significantly reduces signal churn (autocorrelation) and improves the Martin ratio by filtering out high-frequency microstructure noise that currently inflates signal turnover.

