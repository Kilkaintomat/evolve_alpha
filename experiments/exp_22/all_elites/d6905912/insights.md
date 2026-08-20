# Factor `d6905912` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c03d8f02`; explore=`704d4035`; inspirations=`e2df3fed`, `a01281c7`

## Why this mutation
I addressed high signal churn and autocorrelation by replacing the 60-day EMA smoothing with a 10-day decay, improving responsiveness to new information. I also introduced an overnight gap reversal component and non-linear Parkinson volatility scaling to better capture tail-risk and microstructure dynamics.

## Insights used
- The 60-day EMA on the signal creates excessive smoothing (autocorr 0.997) leading to high decay horizon (40 bars). Reduce smoothing window or switch to adaptive decay to improve responsiveness.
- Parkinson volatility ranking is currently subtracted linearly. Test non-linear scaling (e.g., SIGNEDPOWER) to see if volatility penalty captures tail-risk better than simple rank subtraction.
- The signal currently ignores overnight gaps. Incorporating (open/close - 1) as a separate component could provide a distinct, non-correlated source of alpha beyond the 60-day continuous momentum trend.

## Concrete changes from the parent
1. **Replaced the brittle 60-day EMA smoothing with a 10-day DECAYLINEAR to improve information responsiveness.** — High autocorrelation indicates the signal is too sluggish; a shorter decay window allows the strategy to adapt to sudden price changes faster while still keeping turnover managed.
2. **Integrated an overnight gap reversal component using the opening return relative to the previous close.** — Overnight gaps often represent sentiment noise that reverses during the trading day; adding this as a ranked component decorrelates the signal from the pure 60-day momentum trend.
3. **Applied SIGNEDPOWER to the Parkinson volatility rank to non-linearly penalize tail-risk.** — High volatility names often exhibit extreme price ranges that warrant a steeper penalty than linear ranking; non-linear scaling allows for more aggressive filtering of lottery-type stocks.

