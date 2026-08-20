# Factor `8e396688` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`88afc093`; explore=`e01d99ff`; inspirations=`cf3b6caa`, `a9afc4a3`

## Why this mutation
The current factor suffers from high turnover and poor signal-to-noise ratio due to static 60-bar windows and noisy liquidity metrics. This evolution replaces the Amihud illiquidity with a Parkinson range volatility proxy to capture microstructure risk and implements an exponential decay (EMA) mechanism to smooth weights, reducing churn and improving signal persistence.

## Insights used
- [strategy_mutation][harmful][high]
- [parameter_tuning][rigid][medium]
- [mechanism_design][fragile][medium]

## Concrete changes from the parent
1. **Replaced the 60-bar rolling Amihud illiquidity metric with a Parkinson range volatility proxy (log(high/low)^2).** — Parkinson range volatility is a more robust estimator of intraday microstructure friction than raw Amihud, providing a cleaner source of alpha while reducing sensitivity to extreme volume outliers.
2. **Implemented EMA(20) smoothing on the final factor rank input.** — The previous implementation used a 60-bar moving average, which induced significant lag and high turnover. EMA(20) provides a more responsive, persistent signal that dampens noise while maintaining a lower churn profile.
3. **Introduced a volatility-normalized overnight gap component.** — By interacting the overnight gap with a volatility-based filter, we effectively down-weight high-volatility 'lottery' stocks, which improves the selection process and increases the information ratio.

