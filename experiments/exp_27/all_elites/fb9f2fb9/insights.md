# Factor `fb9f2fb9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1746a7be`; explore=`a43503af`; inspirations=`5b4a34a7`, `a99cecc0`

## Why this mutation
The parent factor suffered from extreme sluggishness and low RankICIR due to overly aggressive smoothing, so the strategy reduces the EMA windows to improve responsiveness while introducing a SIGNEDPOWER nonlinearity to focus on high-conviction liquidity events. By incorporating an overnight gap component and replacing dual-EMA with a single DECAYLINEAR, the mechanism gains dynamic sensitivity to recent information flow while preserving structural stability.

## Insights used
- [parameter_tuning][harmful][high]
- [strategy_mutation][beneficial][medium]
- [data_utilization][beneficial][medium]
- [policy_bias][harmful][high]

## Concrete changes from the parent
1. **General pattern: Shift from over-smoothed dual-EMA sequences to single-stage DECAYLINEAR smoothing for responsive information decay.** — Parent's dual-EMA (40, 20) led to an autocorrelation of 0.998, which is excessive; DECAYLINEAR provides a sharper weight to recent flow changes, improving the RankICIR.
2. **Mechanism expansion: Integrate overnight gap returns with intraday price-volume flow.** — Overnight information risk is a distinct source of alpha; combining it with volume-validated flow captures a broader range of microstructure anomalies.
3. **Non-linear scaling: Apply SIGNEDPOWER to flow components before volatility normalization.** — This focuses the signal on extreme liquidity events, reducing the impact of noisy low-volume deviations and improving the RankIC.

