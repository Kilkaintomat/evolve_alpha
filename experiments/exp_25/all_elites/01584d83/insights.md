# Factor `01584d83` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`160bad77`; explore=`812bee27`; inspirations=`1b347e06`, `e2608c9b`

## Why this mutation
The current factor suffers from extreme turnover and high turnover-related fitness penalties. By replacing the noisy 21-day USDRUB delta with a smoother 60-day EMA trend and applying a non-linear scaling (tanh) to the liquidity-volatility ratio, we dampen signal flipping while maintaining stylistic orthogonality.

## Insights used
- [strategy_mutation][harmful][high]: Current signal turnover of 52.1 is excessive, causing significant fitness drag (0.130 turnover_reg).
- [parameter_tuning][fragile][medium]: The 21-bar DELTA for USDRUB regime is likely too noisy, contributing to high turnover.
- [strategy_mutation][beneficial][high]: Add a volatility-adjusted component to the liquidity factor.

## Concrete changes from the parent
1. **Replaced the noisy 21-day delta macro regime flip with an adaptive 60-day trend-following mechanism using tanh scaling.** — High frequency regime switches (21-day delta) caused erratic signal flipping. Moving to a slower 60-day EMA trend for the USDRUB macro factor provides a more stable regime proxy, reducing turnover and improving signal persistence.
2. **Normalized the liquidity-volatility ratio using a tanh-scaled ZSCORE interaction.** — Linear combinations of volatility and liquidity are prone to blowups when denominators are small. Tanh-scaling the ratio clips extreme values and forces the signal into a bounded [-1, 1] range, improving cross-sectional stability.

