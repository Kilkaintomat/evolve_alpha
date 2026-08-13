# Factor `b780f9d3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a1ae36e8`; explore=`4a5feb5b`; inspirations=`2b706ae9`, `43ac2145`

## Why this mutation
The current factor suffers from high signal turnover (124.9). By replacing the 120-day decay with a 252-day decay and adding an overnight-reversal component, we aim to penalize transient noise and exploit mean-reversion in overnight gaps, effectively lowering churn and improving rank consistency.

## Insights used
- turnover_reduction
- mechanism_expansion
- parameter_tuning

## Concrete changes from the parent
1. **Increased signal smoothing window from 120 to 252 bars.** — Extending the decay window directly addresses the high turnover penalty observed in the current factor metrics, allowing for more stable, persistent signal ranking.
2. **Integrated an overnight-reversal component (-1 * overnight gap).** — Capturing the mean reversion of overnight gaps into the intraday period provides a structural alpha source that complements existing trend-following logic and improves signal diversity.
3. **Reduced the Parkinson volatility rank window from 252 to 120 bars.** — Adapting the risk-gating window to a shorter period allows the model to react faster to recent local volatility regime shifts, improving recency-weighted consistency.

