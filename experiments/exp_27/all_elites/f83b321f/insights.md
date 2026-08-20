# Factor `f83b321f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1692ace3`; explore=`c9a6f942`; inspirations=`50e069ab`, `2f981698`

## Why this mutation
I am introducing a macro-conditioned tilt using daily USDRUB changes to reduce style correlation and capture regime-specific alpha, while simultaneously reducing the smoothing window to lower signal decay and improve responsiveness. This combination addresses the identified style correlation (0.812) and the high IC decay (1.8 bars) to improve the overall factor signal-to-noise ratio.

## Insights used
- strategy_mutation [beneficial] [high]: The factor has a high IC decay (1.8 bars) and high autocorrelation (0.946). The 40-day DECAYLINEAR smoothing is likely over-constraining the signal. Reduce smoothing window or introduce faster, shorter-term components.
- mechanism_expansion [beneficial] [high]: The current mechanism is style-correlated (0.812). Introduce a macro-conditioned tilt, such as multiplying the gap signal by USDRUB daily changes, to reduce style correlation and capture regime-specific alpha.

## Concrete changes from the parent
1. **Reduced DECAYLINEAR smoothing window from 40 to 15 days.** — High IC decay and autocorrelation values suggest the previous 40-day window was over-smoothing and lagging. Reducing the window improves signal responsiveness to recent price shocks, critical for reducing turnover costs and capturing rapid regime shifts.
2. **Integrated a macro-conditioned tilt by multiplying the volatility-adjusted gap by the daily USDRUB return trend.** — This targets the high style correlation (0.812) by conditioning the alpha on the USDRUB exchange rate movement, which serves as a proxy for macro-regime shifts in the current market environment.

