# Factor `a3f20486` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`e33e220b`; explore=`f66f2c59`; inspirations=`ba275127`, `6ce48835`

## Why this mutation
This evolution refines the existing momentum and liquidity framework by replacing the short-term 10-day EMA with a 22-day period to reduce turnover, and integrating a dividend-yield component to improve fundamental signal quality. These changes directly address the identified high factor turnover and style redundancy while leveraging a new stable anomaly signal.

## Insights used
- [turnover_optimization]
- [new_mechanism]
- [parameter_tuning]

## Concrete changes from the parent
1. **Increased the EMA smoothing window from 10 to 22 trading days to stabilize rank assignments and reduce signal churn.** — High turnover metrics suggested that the previous 10-day window was capturing excessive microstructure noise; a 22-day window aligns better with the monthly trading cycle and reduces transaction cost drag.
2. **Integrated a 252-day shifted dividend yield as a fundamental signal anchor to decorrelate from pure momentum.** — Dividend yield provides a structural anchor that is not dependent on daily price fluctuation, helping to reduce style correlation with momentum clones and providing a more robust long-term signal component.

