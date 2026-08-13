# Factor `e46f4fbc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a5af477b`; explore=`ead5b795`; inspirations=`e33e220b`, `126ee3a3`

## Why this mutation
I am introducing a 'calendar effect' mechanism and refining the momentum component to improve signal persistence, directly addressing the style correlation and turnover penalty identified in the insights. By combining a seasonal dividend anticipation signal with a more responsive decay on residual momentum, we move away from clunky static regimes toward structure-based anomalies.

## Insights used
- strategy_mutation][beneficial][high]: Style_max_corr (0.728) shows high overlap with canonical factors. Incorporate a 'calendar effect' or 'dividend-anticipation' mechanism from past payouts to distinguish the factor from plain momentum/liquidity clones in the archive.
- strategy_mutation][beneficial][medium]: The momentum component uses decaylinear(60). Given the high turnover, shifting towards a shorter, more responsive decay (e.g., 20 or 30 days) may better capture mean-reversion anomalies prevalent in the MOEX liquidity profile.

## Concrete changes from the parent
1. **Integrated a 252-day trailing dividend yield ranking as a 'calendar/dividend-anticipation' signal to reduce style correlation.** — Adding a fundamental-style anchor helps differentiate the factor from pure residual-momentum clones, which are currently over-represented in the library.
2. **Reduced the residual momentum decay window from 60 to 30 days and sharpened the EMA smoothing.** — This increases responsiveness to short-term mean-reversion anomalies while maintaining enough persistence to be tradeable; it should help lower the turnover penalty by better aligning signal life with information decay.

