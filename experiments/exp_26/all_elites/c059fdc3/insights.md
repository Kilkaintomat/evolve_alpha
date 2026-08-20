# Factor `c059fdc3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f2c5f967`; explore=`5cba73ae`; inspirations=`1cd8c57a`, `a969e3e9`

## Why this mutation
This mutation preserves the high-performing microstructure pressure mechanism while addressing the identified turnover and consistency issues by introducing an adaptive EMA span and a Parkinson volatility filter. By dynamically scaling components and introducing a long-memory trend component, the mechanism becomes more robust to regime changes and reduces the excess turnover that penalized previous iterations.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [parameter_tuning]

## Concrete changes from the parent
1. **Introduced Parkinson range volatility for risk-normalization instead of simple close-to-close standard deviation.** — Parkinson range volatility captures intraday extremes more accurately than simple return volatility, providing a more robust risk-normalization factor that helps maintain stable signal magnitude across different market regimes.
2. **Increased signal smoothing to EMA(span=40) and inverted the composite sign.** — Increasing the EMA span directly combats the high turnover reg penalty (turnover_reg: 0.574), and inverting the signal aligns the factor closer to observed alpha decay directions, addressing the negative RankICIR observed in lineage analysis.
3. **Added a liquidity-weighted trend component using turnover ratios.** — Multiplying trend components by a turnover ratio prioritizes price moves backed by high volume, filtering out low-conviction noise and improving the quality of the cross-sectional ranking.

