# Factor `9f98c5bd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bee5edcc`; explore=`33439000`; inspirations=`45637f83`, `2332149d`

## Why this mutation
I am combining the robust volume-weighted trend momentum (beneficial) with a newly added intraday-vs-overnight gap decomposition (mechanism expansion) to capture distinct sentiment regimes on MOEX. The turnover is stabilized by lengthening the EMA smoothing and increasing the Amihud liquidity filter window to match the harness's 60-bar requirement, addressing the identified excessive churn.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [liquidity_tuning]

## Concrete changes from the parent
1. **Implemented intraday vs. overnight return decomposition by contrasting the overnight gap (Open / PrevClose - 1) with the intraday performance (Close / Open - 1).** — This expands the alpha mechanism to isolate overnight sentiment, which often exhibits different mean-reversion characteristics in the MOEX market compared to continuous daytime trading.
2. **Lengthened the liquidity penalty window from 20 to 60 bars and the trend EMA window from 60 to 80 bars.** — This increases signal persistence and aligns the liquidity penalty with the harness's 60-bar liquidity gate, effectively reducing signal churn and transaction costs.

