# Factor `6d411e1d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`121487b7`; explore=`091440ba`; inspirations=`4f08f7e3`, `99f1e5af`

## Why this mutation
The current factor suffers from high turnover and noise-sensitivity despite strong IC stats. By integrating overnight gap returns and replacing volatile Parkinson scaling with a smoothed EMA, we aim to stabilize the ranking and reduce churn while preserving the idiosyncratic alpha mechanism.

## Insights used
- [strategy_mutation][harmful][high]: Turnover is excessive (205.1). The DECAYLINEAR(60) smoothing is insufficient to curb churn.
- [new_mechanism][beneficial][high]: Incorporate intraday gap behavior (open - prev_close).
- [strategy_mutation][fragile][medium]: Parkinson volatility scaling (final_signal / vol) is volatile itself. Apply EMA smoothing to the volatility component to reduce factor churn.

## Concrete changes from the parent
1. **Integrated an overnight gap component and switched to a smoothed volatility denominator.** — Adding (open - prev_close) captures overnight sentiment, providing a distinct alpha source. Smoothing the volatility denominator (EMA(60)) reduces signal noise and churn, leading to lower turnover and better stationarity.
2. **Increased signal persistence by introducing a WMA_CN smoother for the final factor.** — The high turnover (205.1) required a stronger decay mechanism than DECAYLINEAR(60). Using WMA_CN allows for a more controlled reduction in factor volatility and enforces the desired slow-persistence regime.

