# Factor `342929e0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`710e4425`; explore=`f5630865`; inspirations=`ed4f1acf`, `57e81efd`

## Why this mutation
The factor currently suffers from high turnover and high momentum-style correlation; by incorporating an Amihud microstructure shock as a non-momentum component and refining the liquidity filter, we improve unique signal generation and reduce churn. These changes address the style-crowding and Martin recency instability observed in recent generations.

## Insights used
- Factor turnover is high (112.8), causing a 0.282 penalty. Increase the decay of the momentum component or apply a smoother weight to reduce daily churn and improve ICIR.
- Style_max_corr is high (0.862), indicating the factor is a momentum clone. Incorporate non-momentum data like cross-sectional lead-lag effects to reduce crowding and improve uniqueness.
- Current signal relies on price-volume and momentum. Add an 'Amihud shock' (change in daily Amihud vs its 60-day trend) to capture liquidity-based microstructure alpha directly.

## Concrete changes from the parent
1. **Integration of an Amihud microstructure shock as a non-momentum signal component; specifically the difference between a 5-bar and 60-bar median Amihud ratio.** — This introduces a non-momentum source of alpha based on liquidity shocks, helping lower style_max_corr and diversifying the mechanism away from pure price trends.
2. **Replacement of hard liquidity thresholds with a sigmoid-damped rank filter; specifically using a logistic function on the Amihud ratio relative to its median.** — Soft filters reduce signal churn during regime shifts, directly addressing the observed high turnover penalty and improving signal persistence.
3. **Substitution of the fixed 360-day momentum decay with an adaptive 252-day structure and re-scaling by Parkinson volatility rank.** — Standardizing the momentum lookback and using volatility ranks stabilizes the signal amplitude, which improves Recency Martin ratio performance.

