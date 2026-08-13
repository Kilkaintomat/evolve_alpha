# Factor `ea8b93df` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3fcd40dc`; explore=`07385a4d`; inspirations=`60eaaf9c`, `89f13900`

## Why this mutation
I am preserving the successful Parkinson volatility and volume-correlation mechanisms while introducing a regime-aware volatility filter to address the inconsistent martin_recency. By refining the beta-neutralization window and dynamically scaling volatility impact, I expect to improve both signal consistency and turnover efficiency.

## Insights used
- [turnover_reduction][harmful][high]
- [martin_improvement][fragile][high]
- [parameter_optimization][fragile][medium]

## Concrete changes from the parent
1. **Transitioned from a linear Parkinson volatility rank to a non-linear power-transformed volatility gate; specifically applied SIGNEDPOWER(TS_RANK(p_vol, 60), 2).** — Linear ranking is overly sensitive to mid-range volatility; non-linear power transforms disproportionately penalize extremely high volatility assets, which helps stabilize the long-short book in turbulent regimes.
2. **Reduced the REGBETA lookback window from 60 to 30 days.** — A 30-day window allows for more responsive capture of idiosyncratic alpha, reducing the lag between market regime shifts and the neutralization process.

