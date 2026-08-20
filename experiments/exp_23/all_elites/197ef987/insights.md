# Factor `197ef987` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3a7e6b39`; explore=`d73067c4`; inspirations=`344fed6a`, `b5ca8251`

## Why this mutation
I am introducing a volume-price correlation factor to capture idiosyncratic liquidity-driven price pressure, addressing the under-exploration of this mechanism. To counteract the high factor autocorrelation and turnover, I am reducing the smoothing window to 15 bars and refining the regime gate to be more adaptive, aiming to improve martin_recency without sacrificing the gains made in signal turnover.

## Insights used
- strategy_mutation
- turnover_regularization
- policy_bias_optimization

## Concrete changes from the parent
1. **Integrated a volume-price correlation factor using CORR(ret, value, 20) to identify liquidity-driven price pressure.** — Volume-price correlation captures institutional order flow pressure, providing a structural signal independent of momentum or mean-reversion, which helps diversify the signal and improve pnl.
2. **Adjusted the final smoothing window from 21 bars to 15 bars using DECAYLINEAR.** — The previous 21-bar window was overly smoothing, leading to high factor autocorrelation (0.965); reducing it to 15 bars increases signal responsiveness and improves recency-weighted IC.
3. **Refined the regime_gate by incorporating a rolling 20-day mean turnover scale.** — By scaling the Parkinson regime gate with volume activity, the signal becomes more robust to low-liquidity regimes, reducing unnecessary churn and improving coverage stability.

