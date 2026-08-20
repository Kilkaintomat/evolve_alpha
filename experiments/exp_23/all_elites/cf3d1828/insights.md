# Factor `cf3d1828` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9dd4cdee`; explore=`154f88b9`; inspirations=`7e87178e`, `9c95a0e5`

## Why this mutation
To address the extreme factor persistence and style crowding, I introduced a faster overnight gap component and an intraday range-based volatility metric. This hybrid approach diversifies the mechanism beyond residual momentum and improves responsiveness to short-term market information.

## Insights used
- [strategy_mutation][harmful][high]: Factor autocorrelation is 0.998, indicating extreme sluggishness.
- [strategy_mutation][rigid][high]: Style correlation (0.726) is high, indicating significant overlap with momentum.
- [strategy_mutation][beneficial][medium]: Explore overnight returns (Open/Close gap) as a new mechanism.

## Concrete changes from the parent
1. **Integrated an overnight gap return component (Open/Close) into the momentum calculation.** — Adding the overnight gap captures jump risk and intraday momentum patterns that are not fully reflected in the daily close-to-close residual returns, improving signal diversity.
2. **Replaced simple volatility with an intraday-range-based volatility proxy (Parkinson range).** — The Parkinson range (high/low volatility) is more sensitive to intraday panic and sudden market stress than standard return volatility, helping to dampen the factor during high-risk regimes.
3. **Reduced the momentum window and decay length to increase signal turnover.** — Lowering the DECAYLINEAR window from 40 to 20 days and the momentum window from 60 to 30 days forces the model to incorporate fresher information, directly counteracting the excessive factor autocorrelation.

