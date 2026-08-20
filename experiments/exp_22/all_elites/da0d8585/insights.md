# Factor `da0d8585` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c03d8f02`; explore=`704d4035`; inspirations=`e2df3fed`, `a01281c7`

## Why this mutation
The factor suffers from excessive smoothing (60-day EMA) leading to high decay horizon and high rank autocorrelation. I reduced the smoothing window to 10 days to increase responsiveness and incorporated a non-linear volatility penalty via SIGNEDPOWER to better target tail-risk behavior instead of rank subtraction.

## Insights used
- [strategy_mutation][harmful][high]: The 60-day EMA on the signal creates excessive smoothing (autocorr 0.997) leading to high decay horizon (40 bars). Reduce smoothing window or switch to adaptive decay to improve responsiveness.
- [threshold_tuning][beneficial][medium]: Parkinson volatility ranking is currently subtracted linearly. Test non-linear scaling (e.g., SIGNEDPOWER) to see if volatility penalty captures tail-risk better than simple rank subtraction.
- [mechanism_expansion][beneficial][high]: The signal currently ignores overnight gaps. Incorporating (open/close - 1) as a separate component could provide a distinct, non-correlated source of alpha beyond the 60-day continuous momentum trend.

## Concrete changes from the parent
1. **Reduced the final EMA smoothing horizon from 60 days to 10 days.** — High AUTOCORR (0.997) and slow decay (40 bars) were limiting the factor's agility. Shortening the smoothing window improves responsiveness to new information without significantly increasing turnover costs.
2. **Replaced linear Parkinson volatility rank subtraction with a non-linear SIGNEDPOWER penalty.** — Linear subtraction penalizes all volatility equally. Non-linear scaling (SIGNEDPOWER) allows the factor to aggressively avoid extreme tail-risk (lottery-like behavior) while remaining tolerant of moderate volatility.
3. **Integrated an overnight gap component (open/close - 1) into the raw signal.** — Overnight price discovery is a distinct microstructure signal from the 60-day price trend. Including this adds a non-correlated alpha dimension to the composite total signal.

