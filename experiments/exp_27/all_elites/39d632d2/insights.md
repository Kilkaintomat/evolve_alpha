# Factor `39d632d2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6b29e68d`; explore=`46b4e556`; inspirations=`89c37f70`, `6b830db3`

## Why this mutation
Increased signal decay via EMA(60) to reduce high churn (turnover optimization), incorporated overnight gap returns to expand the mechanism, and replaced unstable Parkinson normalization with a more robust ZSCORE of the range measure.

## Insights used
- The signal decay horizon is too low (ic_decay_horizon_raw=1.0). The 60-bar DECAYLINEAR is likely masking short-term alpha signals. Reduce the decay window to capture microstructure persistence more effectively.
- Signal turnover is excessive (signal_turnover_ann=37.4). The current mechanism relies heavily on high-frequency price patterns that induce churn. Shorten the look-back of the volume intensity filter to reduce turnover.
- The factor ignores overnight gaps. Incorporate the gap component: (open/close.shift(1) - 1). This provides a distinct mechanism from intraday VWAP pressure and typically improves residual capture.

## Concrete changes from the parent
1. **Replaced the short-term EMA/DECAYLINEAR smoothing with a longer-term EMA(60) window.** — Extending the decay window reduces signal churn and suppresses high-frequency noise that was previously leading to excessive turnover costs.
2. **Incorporated an overnight gap return component: (open / close.shift(1) - 1).** — Overnight gaps represent a distinct source of variance unrelated to intraday VWAP pressure, expanding the factor's information capture beyond microstructure execution.
3. **Replaced Parkinson volatility normalization with ZSCORE(parkinson) for scaling.** — ZSCORE normalization is more stable than using a direct divisor, preventing signal explosions during low-volatility periods.

