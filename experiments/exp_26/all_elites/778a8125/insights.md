# Factor `778a8125` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`7f4bcf43`; explore=`0b9820c1`; inspirations=`48bf0958`, `5679cff1`

## Why this mutation
This solution synthesizes momentum and liquidity-based mechanisms while directly addressing the poor Martin ratio and high turnover identified in lineage stats. By replacing a noisy microstructure filter with a lead-lag anomaly and incorporating volatility-normalizing scaling, we aim to improve signal consistency.

## Insights used
- turnover_reduction
- strategy_mutation
- parameter_tuning
- new_mechanism

## Concrete changes from the parent
1. **Integrated an overnight gap component and cross-sectional lead-lag relationship using IMOEX index returns.** — Overnight gaps capture information diffusion, and market lead-lag patterns provide a beta-neutral source of alpha that complements individual stock price trends.
2. **Replaced the brittle simple microstructure filter with TS_STD(ret, 20) volatility scaling.** — Normalizing by recent volatility helps stabilize entries, preventing high-volatility assets from dominating the cross-section and improving the signal's risk-adjusted consistency.
3. **Increased smoothing windows for all components to 60 days.** — Longer windows effectively reduce rank churn (turnover), curbing the high turnover costs identified in the lineage while maintaining alignment with stable liquidity regimes.

