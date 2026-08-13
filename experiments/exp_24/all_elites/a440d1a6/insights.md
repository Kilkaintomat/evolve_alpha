# Factor `a440d1a6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`26ee9d52`; explore=`9d9b51f8`; inspirations=`619733cd`, `9525464b`

## Why this mutation
I am addressing the identified sluggishness (0.998 autocorrelation) by significantly shortening the DECAYLINEAR smoothing from 60 to 20 days and replacing the 120-day volatility scaler with a more responsive 30-day window. Additionally, I introduced an overnight return component to capture distinct alpha sources that complement the existing beta-residual and microstructure signals, aiming to improve the low RankIC.

## Insights used
- [strategy_mutation][harmful][high]: Factor displays extreme rank autocorrelation (0.998) and a long information decay (40 bars). The mechanism is too sluggish; reduce DECAYLINEAR window from 60 to 20 to capture faster regime pivots.
- [threshold_tuning][rigid][medium]: Parkinson range volatility (120-day) is overly smoothed, leading to poor adaptation. Replace with a shorter 20-30 day window to make the volatility scaler more responsive to recent market shocks.
- [new_mechanism][beneficial][high]: Introduce overnight/intraday split: calculate the return gap (open/prev-close) versus the intraday return (close/open). The existing model ignores overnight information, which is a significant alpha source.

## Concrete changes from the parent
1. **Increased signal agility by reducing the DECAYLINEAR smoothing window from 60 to 20 bars.** — High rank autocorrelation indicates a sluggish factor that incurs high opportunity costs in volatile regimes; reducing the horizon allows the strategy to capture regime shifts more effectively, improving information decay dynamics.
2. **Improved volatility scaling responsiveness by replacing a 120-day Parkinson window with a 30-day window.** — Long-window volatility estimators fail to adapt to abrupt regime changes; a shorter window ensures that the signal scaling is reflective of current market stress levels, protecting the book during drawdowns.
3. **Added an overnight return component (open/prev-close) to the microstructure signal structure.** — Overnight information is distinct from intraday price action and often contains unique alpha. Including this component creates a more diversified signal, potentially improving RankIC and reducing dependence on single-day intraday trends.

