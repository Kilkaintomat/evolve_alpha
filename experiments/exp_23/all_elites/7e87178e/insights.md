# Factor `7e87178e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fcc75cf5`; explore=`95d9c5a1`; inspirations=`78d5b328`, `6370cf47`

## Why this mutation
I am combining the microstructure signals (gap and flow pressure) from the second parent with the robust normalization and improved decay structure proposed in the insights to reduce turnover. By lengthening the signal decay and using ranked volume-liquidity weighting, I expect to stabilize the signal and improve the RankICIR/turnover tradeoff.

## Insights used
- turnover_optimization
- strategy_mutation
- threshold_tuning

## Concrete changes from the parent
1. **Increased decay window from 20 to 60 days to reduce signal churn; replaced simple scaling with 60-day Rank-based normalization.** — High turnover was identified as a primary drag on fitness; lengthening the decay window and using rank normalization reduces excessive reactive trading while preserving the signal's information content.
2. **Integrated an Amihud-style liquidity denominator (volume-to-value ratio) into the signal scaling.** — This replaces raw volatility scaling with a liquidity-aware measure, helping to filter out noise in illiquid stocks and preventing style drift into high-volatility regimes.

