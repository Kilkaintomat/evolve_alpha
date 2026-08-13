# Factor `1fc12275` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5e0d4de5`; explore=`b1720bce`; inspirations=`62a1979f`, `e7b15cad`

## Why this mutation
I am introducing a macro-regime filter using Brent oil returns to modulate signal strength, addressing the low martin_recency risk seen in the parent factor. I am also reducing the beta estimation window to 20 days and the Parkinson volatility window to 63 days to improve responsiveness to changing market regimes while maintaining the structural integrity of the idiosyncratic alpha mechanism.

## Insights used
- High turnover (117.4) significantly erodes fitness via the turnover regularizer (0.293).
- The B2_sharpe (0.454) is lower than the long-only sharpe (0.66).
- Introduce a macro-regime tilt by multiplying the factor by the trend of Brent or USDRUB.

## Concrete changes from the parent
1. **Integrated a macro-regime filter using Brent oil returns (60-day trend) to dampen factor exposure during adverse market conditions.** — Adding exogenous context helps modulate the signal against broader risk regimes, which historical data suggests improves consistency (martin_recency) in market-neutral books.
2. **Reduced beta estimation window from 60 to 20 days and Parkinson volatility window from 252 to 63 days.** — Shorter windows align the risk-neutralization process more closely with the signal's information decay, reducing lag and noise that previously compromised B2_sharpe.

