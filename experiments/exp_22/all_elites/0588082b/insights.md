# Factor `0588082b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`45ea9d4d`; explore=`98d0ab08`; inspirations=`db9e0467`, `e4ffca24`

## Why this mutation
The current model suffers from high turnover and weak residualization. I am introducing a cross-sectional residualization step for the alpha score and replacing the rigid 10d intraday reversal with a smoother 40d EMA-based friction metric to improve signal persistence and reduce noise.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][harmful][high]
- [threshold_tuning][rigid][medium]

## Concrete changes from the parent
1. **Implemented cross-sectional residualization of the signal using ZSCORE(x - TS_MEAN(x, 60)).** — This ensures the final ranking is genuinely beta-neutral and cross-sectionally distinct from market-wide trends, directly addressing the negative b2_net_pnl found in the parent metrics.
2. **Increased intraday reversal lookback from 10d to 40d and replaced raw rank with smoother EMA.** — High turnover was identified as a major penalty; slower decay on the microstructure component reduces churn while maintaining the mean-reversion signal.

