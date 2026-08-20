# Factor `a76fe55d` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`53e4ac03`; explore=`d7afff91`; inspirations=`cf1fd631`, `be08b9aa`

## Why this mutation
I am combining the robust trend-linearity and volatility-normalization from the second parent with a dampened reversal mechanism to address the high turnover identified in lineage insights. By normalizing the signal components and using a 21-day reversal window, I expect to improve RankICIR and reduce turnover-related volatility penalties.

## Insights used
- The signal currently uses an additive combination of 30d trend linearity and a 5d reversal. The low IC and poor Sharpe suggest these components conflict; introduce a nonlinearity using SIGNEDPOWER or EXP.
- Factor turnover (122.0) is too high given the fitness regularizer (0.305). Increase the lookback window for the reversal component from 5 bars to 10 or 21 to reduce churn.
- The model lacks long-term microstructure information. Incorporate intraday range (high-low)/close as a volatility proxy to refine the denominator in 'raw_signal' instead of relying solely on standard deviation of returns.

## Concrete changes from the parent
1. **Extended the reversal window from 5 to 21 days and applied a scaling nonlinearity.** — Increasing the reversal window reduces the frequency of signal flips, which directly addresses the high signal turnover found in lineage metrics. Scaling with tanh/signedpower prevents outliers from dominating the cross-section.
2. **Replaced return-based volatility normalization (TS_STD) with a Parkinson-based intraday range proxy.** — Parkinson range is a more robust estimator of intraday volatility and is less susceptible to the mean-reversion noise found in pure return standard deviations, improving the signal-to-noise ratio of the trend component.

