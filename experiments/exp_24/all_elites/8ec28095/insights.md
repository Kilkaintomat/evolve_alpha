# Factor `8ec28095` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`26ee9d52`; explore=`829fa510`; inspirations=`619733cd`, `1d402261`

## Why this mutation
I am introducing a liquidity-beta component to decorrelate from reversal styles and increasing the DECAYLINEAR window to address the high turnover penalty observed in the lineage. By combining these structural changes with a faster 21-day market-residualization, the mechanism becomes more robust to market regimes while better managing the turnover regularizer.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_expansion][fragile][high]
- [parameter_tuning][rigid][medium]

## Concrete changes from the parent
1. **Increased signal smoothing window and optimized neutralization frequency; specifically increased DECAYLINEAR window from 15 to 60 bars and shortened the REGBETA window from 60 to 21 bars.** — Increasing the decay window significantly reduces churn and turnover costs, while shortening the beta-estimation window allows for more adaptive market-neutralization during volatile regimes.
2. **Added a liquidity-beta component based on the Amihud anomaly; specifically calculated as SIGNEDPOWER(abs(ret)/(value + 1e-9), 0.5).** — Incorporating an Amihud-style liquidity strain measure diversifies the signal mechanism away from pure reversal, potentially improving the style_max_corr and broadening the source of alpha.

