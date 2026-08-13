# Factor `5f5de88a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2550512d`; explore=`0a562f67`; inspirations=`39c17fc3`, `193db457`

## Why this mutation
This model addresses the high signal turnover and poor drawdown consistency by combining multi-horizon momentum with a path-quality penalty, while smoothing the macro-regime interaction to reduce noise. By incorporating a short-term reversal component and lengthening the EMA span, we expect to stabilize the signal and improve the RankIC t-stat.

## Insights used
- turnover_optimization
- strategy_mutation
- policy_bias

## Concrete changes from the parent
1. **Introduced a multi-horizon momentum framework combined with a microstructure reversal term.** — Replacing single-horizon momentum (60d) with a weighted average of 20/60/120 day returns captures broader trend stages, while adding an inverse 5-day return component directly targets the short-term reversal anomaly missing in the current model.
2. **Replaced raw USDRUB trend with a binary regime indicator using SIGN(DELTA).** — Raw macro trends are susceptible to large outliers that can distort the entire signal. Using the sign of the trend captures the directionality of the regime shift without being overly sensitive to extreme values.

