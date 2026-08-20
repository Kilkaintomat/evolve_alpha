# Factor `b71962bb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`46c4199f`; explore=`66bb3c14`; inspirations=`b9e1567e`, `84457208`

## Why this mutation
The previous signal suffered from excessive turnover (610.1) caused by a short DECAYLINEAR window and raw gap-based signals. I have introduced a 60-day EMA to smooth the idiosyncratic trend and increased the DECAYLINEAR window to 100 to significantly reduce turnover and stabilize the ranking, while re-introducing beta-neutralization to improve systematic risk management.

## Insights used
- The signal_turnover_ann is 610.1, causing a high turnover regularizer that drags fitness down.
- The 20-bar DECAYLINEAR smoothing is insufficient to stabilize the signal.
- Re-examine the ranking stability; consider using a longer smoothing window (e.g., 60-bar EMA) instead of DECAYLINEAR(20).

## Concrete changes from the parent
1. **Replaced short-window DECAYLINEAR with a longer 100-bar decay window and introduced a 60-day EMA for signal smoothing.** — Increasing the smoothing window directly addresses the excessive signal turnover and high regularizer penalty observed in previous iterations, allowing for a more stable long-only ranking.
2. **Re-introduced beta-neutralization using a trailing 252-day REGBETA.** — Beta-neutrality is essential for capturing idiosyncratic alpha and protecting the strategy from systematic market moves, which was missing in recent high-turnover variants.

