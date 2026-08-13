# Factor `6a832815` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0e39c4f6`; explore=`fb42616f`; inspirations=`2d3a2067`, `c2df0cca`

## Why this mutation
The current factor suffers from excessive signal turnover (87.0) and poor responsiveness to recent drawdown environments. I implemented a Parkinson range volatility component to robustly capture trend conviction and replaced the overly aggressive EMA smoothing with a more adaptive non-linear decay to balance signal persistence and responsiveness.

## Insights used
- turnover_optimization: beneficial: high
- performance_tuning: beneficial: high
- strategy_mutation: neutral: medium

## Concrete changes from the parent
1. **Introduced a Parkinson volatility component for trend conviction filtering.** — Replacing standard correlation metrics with range-based volatility (high/low) provides a more robust proxy for intraday trend conviction, which helps isolate idiosyncratic alpha from noise.
2. **Replaced EMA(252) with a non-linear adaptive decay structure.** — The previous 252-bar EMA caused massive lag and turnover penalties. A shorter, adaptive decay window provides faster responsiveness to regime shifts while keeping turnover within reasonable bounds.

