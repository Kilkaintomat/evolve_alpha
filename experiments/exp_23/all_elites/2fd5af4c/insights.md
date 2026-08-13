# Factor `2fd5af4c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`15ba0d23`; explore=`0a3e9f35`; inspirations=`e6e8cf89`, `c962b132`

## Why this mutation
The signal exhibits high turnover and high style-max-corr. I will introduce an overnight gap return component and apply stronger smoothing to the final combined alpha, which should reduce churn while providing an independent structural alpha source to diversify the style.

## Insights used
- [strategy_mutation][beneficial][high]
- [style_diversification][fragile][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Integration of overnight returns as an alpha leg; specifically added (open / close.shift(1) - 1.0) to capture gap-based information.** — Overnight returns often contain structural information distinct from intraday momentum; adding this component diversifies the signal source and reduces style correlation.
2. **Increased signal stabilization via DECAYLINEAR smoothing of the final composite signal.** — High raw turnover (155.6) and low rank autocorrelation suggest the signal is too responsive to daily noise; smoothing the final aggregate stabilizes rankings and reduces turnover costs.

