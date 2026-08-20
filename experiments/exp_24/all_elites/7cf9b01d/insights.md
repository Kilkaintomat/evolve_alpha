# Factor `7cf9b01d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`38d69115`; explore=`61e7879c`; inspirations=`c1a69629`, `7def41d8`

## Why this mutation
The signal turnover is currently too high due to 90-day smoothing, so I reduced the decay window and introduced a 'daytime' momentum leg (close - open) to complement the existing overnight gap, improving signal diversity and responsiveness.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [strategy_mutation]

## Concrete changes from the parent
1. **Shortened the DECAYLINEAR smoothing window from 90 to 30 days.** — Signal turnover was too high; a shorter smoothing window allows the factor to capture recent price movements more agilely, reducing the lag that previously necessitated long, churn-inducing smoothing.
2. **Added a 'daytime' momentum leg (close - open) to contrast with the overnight gap.** — This exploits intraday information diffusion to complement the existing overnight gap, diversifying the alpha sources and improving signal quality.

