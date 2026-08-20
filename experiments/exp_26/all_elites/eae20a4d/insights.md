# Factor `eae20a4d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bee5edcc`; explore=`45637f83`; inspirations=`41b2adb7`, `38133570`

## Why this mutation
This mutation introduces a 'gap' component to capture overnight sentiment and upgrades the microstructure filter to an Amihud-based liquidity shock, reducing style correlation and improving tail risk management. The weighting is adjusted based on recent performance guidance to balance momentum and reversal mechanisms.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [threshold_tuning]
- [mechanism_expansion]
- [liquidity_tuning]

## Concrete changes from the parent
1. **Integrated an overnight gap component (Open / PrevClose - 1) to isolate overnight sentiment from intraday dynamics.** — Overnight information flow often exhibits distinct mean-reversion characteristics in the MOEX market; isolating this provides a new, uncorrelated alpha component.
2. **Replaced the simple Close/VWAP divergence with an Amihud-based liquidity shock normalized by 60-day turnover.** — The original microstructure filter was style-correlated; the Amihud-based shock better captures execution friction and provides a more robust, liquidity-sensitive signal.
3. **Refined gating logic by using non-linear Parkinson volatility transforms and increasing the liquidity penalty window to 60 days.** — Expanding these windows aligns the factor's internal risk controls with the harness's 60-day liquidity and membership calculation criteria, stabilizing the factor's coverage and turnover.

