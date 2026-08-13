# Factor `e6ccca52` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2570b99c`; explore=`bd9674a3`; inspirations=`72be62d8`, `1e53bcc5`

## Why this mutation
The signal turnover was excessively high, so I implemented a 45-day EMA smoothing window to align with the T+1 execution lag and reduce turnover costs. I also added a volume-weighted momentum component, which acts as a conditioning multiplier to prioritize high-liquidity, high-conviction trends, improving signal robustness.

## Insights used
- High signal turnover (134.7) yields a large regularizer (0.337). Reduce turnover by increasing EMA smoothing window from 8 to 30+ to stabilize the signal and improve fitness.
- The factor relies on raw prices (close/open). Use VOLUMES or TURNOVER as a conditioning multiplier (e.g., volume-weighted momentum) to improve Alpha robustness against low-liquidity spikes.

## Concrete changes from the parent
1. **Increased EMA window for smoothing to 45 bars.** — Increasing the smoothing window significantly reduces signal churn and turnover costs, which are primary drivers of the turnover regularizer penalty. This makes the signal more persistent and suitable for T+1 execution.
2. **Applied volume-turnover scaling to the momentum signal.** — Scaling by turnover/median_turnover identifies high-liquidity, high-conviction momentum, filtering out low-volume, noisy price moves that fail to translate into stable alpha.

