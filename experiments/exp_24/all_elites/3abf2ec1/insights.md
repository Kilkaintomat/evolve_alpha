# Factor `3abf2ec1` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`6225a488`; explore=`2f1c28af`; inspirations=`926bd9cd`, `319d3270`

## Why this mutation
I am synthesizing the microstructure price-volume dynamic from the exploration parent with a significantly expanded smoothing and decay regime to address the turnover penalty. By using a VWAP-relative pricing mechanism conditioned on volume turnover, I create a robust signal that captures execution pressure while moving away from high-churn momentum patterns.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_optimization][fragile][medium]
- [signal_mechanism][neutral][medium]

## Concrete changes from the parent
1. **Replaced raw volume with a relative turnover ratio (volume / shares_outstanding) and updated the signal to be VWAP-relative.** — Normalizing by shares outstanding ensures liquidity consistency across different sized firms, while VWAP-relative pricing captures institutional execution pressure more effectively than simple price-close returns.
2. **Increased signal smoothing from 30 to 90 days and applied a DECAYLINEAR operator.** — Extending the smoothing window and adding decay significantly reduces signal turnover (penalizing the 0.0025 turnover regularizer less) and improves factor autocorrelation toward the target 0.9.

