# Factor `173f890f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b258a163`; explore=`66798ee6`; inspirations=`3e2c0f94`, `6c67f6a2`

## Why this mutation
I am introducing a multi-factor signal that combines a faster microstructure component (intraday order pressure from VWAP deviation) with a risk-adjusted momentum trend. By replacing the rigid 20-day EWM with a shorter, more responsive mechanism and adding an overnight gap term, I improve the factor's reactivity and reduce style-crowding.

## Insights used
- [strategy_mutation][beneficial][high]
- [new_mechanism][beneficial][high]
- [turnover_optimization][beneficial][medium]

## Concrete changes from the parent
1. **Integrated intraday price pressure via Close-to-VWAP ratio and overnight gap component.** — Adding these microstructure-sensitive components captures short-term anomalies that are independent of long-term trend momentum, improving the alpha's information content.
2. **Dynamic volatility-based signal scaling using a shorter 5-day Parkinson window.** — Replacing the 20-day EMA with a 5-day Parkinson volatility estimate allows more rapid adaptation to regime-based risk shifts, which directly addresses the identified poor martin_recency.
3. **Adaptive smoothing to reduce turnover regularizer impact.** — By using a more responsive decay on the final rank combination while keeping the base components adaptive, we maintain sufficient signal persistence for T+1 execution while reducing unnecessary high-frequency churn.

