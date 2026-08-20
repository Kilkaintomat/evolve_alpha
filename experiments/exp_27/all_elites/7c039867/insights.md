# Factor `7c039867` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fbfb025b`; explore=`1746a7be`; inspirations=`5b4a34a7`, `a99cecc0`

## Why this mutation
The current factor suffers from high autocorrelation and high style correlation; by incorporating a lead-lag residual component and using a non-linear transform on price pressure, we break the reliance on simple microstructure proxies and improve signal responsiveness to beta-residual returns.

## Insights used
- [strategy_mutation][beneficial][high]: The current factor relies on simple residuals. Incorporate a lead-lag component using CORR(ret, mkt_ret.shift(1), 20) to capture beta-sensitivity shifts that the current beta-neutral book B2 projection might be missing.
- [indicator_refinement][beneficial][medium]: Price pressure (close/vwap) is currenty linear. Introduce a non-linear transform like SIGNEDPOWER(price_pressure, 0.5) to dampen extreme outliers that increase MDD (0.486) without hurting the rank IC.

## Concrete changes from the parent
1. **Integration of a lead-lag beta-sensitivity component using the rolling correlation between stock returns and lagged market returns.** — By adding a lead-lag residual component (CORR(ret, mkt_ret.shift(1), 20)), we allow the factor to capture beta-sensitive micro-trends that are often mispriced in the short term, improving the beta-neutral book performance.
2. **Application of non-linear scaling (SIGNEDPOWER) to price-vwap pressure and Parkinson volatility features.** — Dampening extreme price pressure signals using a square-root power transformation reduces the impact of outliers on the cross-sectional ranking, leading to lower MDD and more stable Rank IC.

