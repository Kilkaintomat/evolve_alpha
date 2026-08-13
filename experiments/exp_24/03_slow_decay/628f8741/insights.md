# Factor `628f8741` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e083dec7`; explore=`0ce8174a`; inspirations=`19db83bc`, `a5ab777b`

## Why this mutation
Increased the DECAYLINEAR window for the overnight gap to improve signal persistence and reduce turnover. Replaced the 20-day standard deviation with Parkinson range volatility to provide a more stable, consistent risk-dampening mechanism, addressing drawdown consistency and Martin ratio concerns.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][fragile][high]
- [parameter_tuning][beneficial][medium]

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window for the overnight gap component from 60 to 240 days.** — High turnover (59.7) was driven by the fast-moving gap signal. Lengthening the decay profile stabilizes rank autocorrelation and reduces the turnover regularizer penalty.
2. **Replaced the 20-day return volatility penalty with a 60-day Parkinson range volatility dampener.** — Standard return volatility is too reactive; Parkinson volatility captures intraday range risk more effectively, improving the Martin ratio and drawdown consistency.

