# Factor `3448973b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`28430cd5`; explore=`9aaf77b4`; inspirations=`1d4a2b6c`, `085dacba`

## Why this mutation
Acting on the harmful high turnover (49.0) and poor martin_recency (-3.8) insights, I am replacing the excessive 252-day decay smoothing with a more responsive 60-day window and introducing a trend-quality filter (RSQUARE_T) to suppress noisy, non-trending names. This targets better turnover management and more consistent risk-adjusted returns by filtering out illiquidity traps.

## Insights used
- [strategy_mutation][harmful][high]: Current signal turnover (49.0) is too high due to 252-day DECAYLINEAR smoothing.
- [strategy_mutation][harmful][high]: Martin_recency is poor (-3.8), suggesting recent performance decline. Introduce a 'trend quality' factor (e.g., RSQUARE_T of price against time) to filter out names with noisy, non-trending paths.
- [strategy_mutation][beneficial][medium]: The final ZSCORE normalization is standard but ignores tail behavior. Use a rank-based squash function (e.g., tanh(zscore)) to limit the influence of outliers.

## Concrete changes from the parent
1. **Reduced smoothing window from 252 days to 60 days in DECAYLINEAR to lower signal lag and improve responsiveness to recent market regimes while staying within reasonable turnover limits.** — High autocorrelation and high decay horizons often stem from overly aggressive smoothing which captures outdated information. A shorter window allows the signal to reflect current price dynamics better.
2. **Introduced an RSQUARE_T-based trend filter to scale the signal, prioritizing names with strong, consistent price trends over time.** — This acts as a quality filter, suppressing noisy signals in oscillating or range-bound stocks that often cause whipsaw losses and high drawdown.
3. **Replaced simple ZSCORE final signal standardizer with a tanh-based squashing function applied to the ZSCORE.** — Tanh limits the impact of extreme outliers in the signal distribution, which helps in preventing large, unstable weight shifts that increase MDD and turnover.

