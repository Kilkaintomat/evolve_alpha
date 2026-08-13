# Factor `1cebcc6d` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`96d8b66c`; explore=`237e0bd3`; inspirations=`573b613d`, `5f69cdb7`

## Why this mutation
I am refining the microstructure-driven pressure signal to incorporate a more robust overnight gap component and a slower, more stable decay mechanism to address the high signal turnover observed in the lineage. By replacing the brittle EMA with a DECAYLINEAR mechanism and adding a volatility-of-volatility gate, the factor should achieve better Martin recency and lower churn.

## Insights used
- Factor autocorrelation (0.816) and signal turnover (68.5) are too high. Increase the EMA smoothing window beyond 60 to slow down the signal generation and reduce turnover costs.
- The pressure signal (close/vwap - 1) is a strong liquidity anomaly. Consider adding a term for the overnight gap (open/close.shift(1)-1) to decompose intraday vs overnight price action.
- The turnover regularizer (0.171) is significantly penalizing the fitness. Switch to a slower decay function (e.g., DECAYLINEAR) instead of static EMA to improve turnover efficiency.

## Concrete changes from the parent
1. **Replaced short-term EMA smoothing with long-window DECAYLINEAR (120-day) persistence.** — This change enforces a longer memory on the alpha signal, reducing daily churn and minimizing the turnover penalty which was the primary drag on the fitness of the parent.
2. **Introduced an overnight gap component (open/prev_close - 1) into the pressure signal.** — Adding this component allows the model to distinguish between intraday institutional exhaustion and overnight information gaps, broadening the alpha mechanism beyond simple VWAP reversion.
3. **Integrated a 60-day volatility-of-volatility (vol-of-vol) gate to dampen signal sensitivity.** — This acts as a protective guard during regimes of erratic price behavior, addressing the poor Martin recency scores and improving risk-adjusted performance.

