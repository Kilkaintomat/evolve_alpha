# Factor `a42b1ddd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`53e4ac03`; explore=`a0d9fd2c`; inspirations=`cf1fd631`, `9dad1680`

## Why this mutation
The signal architecture is refined by replacing the noisy Parkinson range-based vol normalization with a more stable, longer-term decay-linear volatility dampener to improve martin_recency. I introduce a regime-conditional USDRUB trend factor to provide macro-context and reduce style correlations, aligning the signal with the objective of persistent, non-crowded anomalies.

## Insights used
- High signal turnover (214.9) significantly penalizes fitness.
- The negative martin_recency (-5.936) shows poor consistency and high drawdown impact.
- Add a macro-regime filter, such as USDRUB trend-conditional scaling, to adjust exposure when macro risks are high, moving away from pure style-clone territory.

## Concrete changes from the parent
1. **Implemented a regime-adaptive USDRUB trend filter. Specifically, calculated the 20-day return of USDRUB and used its sign to scale the alpha signal conviction.** — Adding macro-regime information helps the factor adapt its exposure to currency-sensitive market regimes, reducing reliance on pure asset-level momentum and lowering style-max-corr.
2. **Replaced short-term volatility normalization with a 60-day decay-linear smoothed Parkinson range volatility measure.** — Smoothing the volatility dampener reduces the noise-amplification seen in the previous version, directly aiming to improve the martin_recency score and reduce trading turnover.

