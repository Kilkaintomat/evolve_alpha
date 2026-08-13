# Factor `046150f1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5cf624b2`; explore=`38bba9a5`; inspirations=`d95b3c89`, `0e3e9157`

## Why this mutation
Used Parent 2's components as the building blocks for a more robust signal, while applying Parent 1's insights on turnover reduction and volatility gating to stabilize the mechanism. The introduced changes replace stale long-horizon EMA smoothing with adaptive, regime-aware components to improve rank IC and net PnL consistency.

## Insights used
- Turnover (signal_turnover_ann=62.8) is high relative to the regularizer penalty. The current EMA(20) smoothing is insufficient. Increase the EMA span to 40-60 to reduce churn and improve net fitness.
- The pressure signal (close/vwap - 1) is a short-term mean reversion component but is currently heavily outweighed by slower signals, causing poor IC consistency (rank_ic = -0.0025).
- Lack of overnight vs. intraday volatility discrepancy. Introduce Parkinson/Garman-Klass volatility scaling to isolate intraday momentum vs overnight gaps, as current signals lack structural tail-risk awareness.

## Concrete changes from the parent
1. **Increased the EMA span for signal smoothing from 20 to 60 periods.** — Higher smoothing reduces signal noise and churn, effectively lowering the gross turnover and the associated penalty costs while maintaining the signal's information horizon.
2. **Integrated an intraday-to-overnight volatility ratio to dynamically gate the alpha components.** — Volatility-based gating prevents the signal from being dominated by high-noise periods, which historically improved Sharpe and reduced drawdown exposure in similar regimes.
3. **Re-weighted alpha components to favor the high-alpha mean reversion pressure signal.** — Shifting weights towards mean reversion improves rank IC consistency, as the original weights were dominated by slow-moving signals that lagged regime shifts.

