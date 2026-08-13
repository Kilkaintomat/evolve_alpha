# Factor `ff7576af` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`99f1e5af`; explore=`d951f7bd`; inspirations=`41b2adb7`, `41babfed`

## Why this mutation
I am preserving the successful overnight/intraday return decomposition while introducing a Parkinson range volatility gate to address the Martin ratio fragility and high turnover. By incorporating a volume-weighted trend and replacing the fixed EMA with a volatility-adaptive smoothing mechanism, I aim to align signal responsiveness with MOEX regime shifts.

## Insights used
- [strategy_mutation][beneficial][medium]
- [turnover_optimization][beneficial][high]
- [parameter_tuning][rigid][medium]

## Concrete changes from the parent
1. **Integrated a dynamic Parkinson range volatility gate to replace static smoothing, allowing signal dampening during high-volatility regimes.** — The Parkinson range provides a more robust, intra-day measure of price action than constant EMA, which helps stabilize risk-adjusted performance during market shocks.
2. **Implemented a volume-weighted return component to augment the overnight/intraday reversal logic.** — Volume-weighted trends identify genuine institutional conviction rather than simple price drift, improving signal quality and rank correlation.

