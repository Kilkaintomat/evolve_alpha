# Factor `08577401` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`39d632d2`; explore=`e2d7764f`; inspirations=`d9e84b37`, `d5ae43bd`

## Why this mutation
I integrated a market-regime conditional weight for the overnight gap to address the predictive misalignment and replaced the aggressive DECAYLINEAR(60) with a more adaptive weighted moving average (WMA) to better control turnover and signal decay. These changes leverage the insights regarding threshold tuning and strategy mutation to improve signal responsiveness while maintaining low turnover.

## Insights used
- [strategy_mutation][beneficial][medium]
- [turnover_regularization][rigid][medium]
- [threshold_tuning][fragile][medium]

## Concrete changes from the parent
1. **Conditioned the overnight gap signal using the sign of the market's overnight move.** — Multiplying the gap by the market's trend aligns individual security discovery with broader systemic regimes, reducing noise and improving predictive signal quality.
2. **Replaced DECAYLINEAR with a WMA_CN (Weighted Moving Average) for temporal smoothing.** — WMA provides a more flexible decay profile than the rigid linear decay, allowing for better management of signal persistence and turnover reduction.
3. **Increased the weight of the price_pressure component.** — Amplifying the contribution of microstructure price pressure helps the signal better reflect institutional order flow accumulation, addressing the under-weighted status noted in previous observations.

