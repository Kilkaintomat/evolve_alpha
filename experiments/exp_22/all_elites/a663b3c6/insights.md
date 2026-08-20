# Factor `a663b3c6` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`f2cc12a9`; explore=`191cfc9d`; inspirations=`407b1085`, `9dad1680`

## Why this mutation
I am synthesizing the high-conviction residual momentum trend from Parent 1 with the adaptive microstructure pressure and macro-regime conditioning from Parent 2. By replacing the brittle binary absolute momentum filter with a continuous signal-to-noise ratio and extending EMA windows to 252 days, I reduce turnover costs while maintaining responsiveness. This hybrid approach isolates idiosyncratic alpha by combining trend, macro-regime, and liquidity-pressure signals into a unified rank.

## Insights used
- [turnover_reduction][beneficial][high]
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Replaced the binary absolute momentum filter with a continuous SNR-based weighting.** — Binary filters create sharp entry/exit points that induce turnover and ignore nuance; a continuous SNR (EMA ratio) allows for smoother position sizing, directly improving recency-weighted Martin ratio.
2. **Extended EMA lookback windows to 252 days for trend components.** — The previous short-window signals were too reactive, inflating signal turnover (193.4) and increasing costs. Longer windows filter noise and improve rank autocorrelation, which reduces turnover regularizer penalties.
3. **Introduced a liquidity-interaction term between turnover ratio and price impact.** — Integrating liquidity-beta components allows the factor to avoid illiquid assets during high-volatility shifts, improving risk-adjusted returns in MOEX.

