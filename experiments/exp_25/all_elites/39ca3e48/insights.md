# Factor `39ca3e48` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`205a1a5f`; explore=`1d57894b`; inspirations=`011484b2`, `7d5947c2`

## Why this mutation
I am introducing an overnight gap component to complement the VWAP pressure, and replacing the standard EMA with a DECAYLINEAR to improve responsiveness to recent data without increasing churn. By normalizing these inputs with ZSCORE, I align with the identified strategy of reducing extreme outliers while maintaining signal directionality.

## Insights used
- [mechanism_design][beneficial][high]
- [new_mechanism][beneficial][high]
- [parameter_tuning][fragile][medium]

## Concrete changes from the parent
1. **Integration of overnight return gaps into the signal mechanism, calculated as (Open/PrevClose-1).** — Overnight returns provide information about overnight news and positioning that is often orthogonal to intraday VWAP pressure, improving the information coefficient.
2. **Replaced standard EMA with DECAYLINEAR for smoothing, prioritizing recent data points over historical ones.** — DECAYLINEAR reduces lag compared to EMA, allowing the signal to react more promptly to volatility shifts while still mitigating noise.
3. **Applied cross-sectional ZSCORE to individual signal components before summation.** — ZSCORE normalization limits the impact of outliers and ensures that components with different scales (e.g., price pressure vs overnight gap) contribute equally to the final ranking.

