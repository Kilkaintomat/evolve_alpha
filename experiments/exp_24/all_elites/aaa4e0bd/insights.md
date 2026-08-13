# Factor `aaa4e0bd` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`c22ff058`; explore=`2dea3b9f`; inspirations=`a53b1fe3`, `829fa510`

## Why this mutation
Addressed high signal turnover and poor drawdown management by shifting to a recursive EMA smoothing structure and a volatility-adjusted signal scaling mechanism. These changes improve signal persistence and penalize volatile assets to stabilize performance in the long-only book.

## Insights used
- High turnover (34.3) is significantly eroding fitness (0.086 penalty). Current DECAYLINEAR(252) smoothing is insufficient. Introduce stronger persistence by replacing simple decay with a recursive EMA shift.
- The martin_recency (-5.011) indicates poor drawdown management. Incorporate a volatility-adjustment layer (e.g., divide final signal by rolling 252-day return std) to penalize high-volatility names.

## Concrete changes from the parent
1. **Replaced non-recursive decay with a custom recursive EMA smoothing structure to enhance signal persistence.** — Non-recursive decay models often fail to capture sustained trends without extreme turnover. Using a recursive structure allows for smoother transitions between signal states, reducing the turnover regularizer penalty.
2. **Introduced rolling 252-day volatility scaling to the final alpha signal.** — Normalizing the signal by its own annualized volatility penalizes high-variance assets that contribute to drawdowns, directly addressing the poor martin_recency metrics and improving risk-adjusted returns.

