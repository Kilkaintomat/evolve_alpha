# Factor `e511da47` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0a562f67`; explore=`39c17fc3`; inspirations=`2550512d`, `7fa2f275`

## Why this mutation
I am introducing a multi-horizon momentum approach to capture diverse decay stages and replacing the noisy raw USDRUB trend with a binary regime indicator, balancing strong legacy fitness with refined microstructure inputs. This strategy directly addresses the high signal turnover and style correlation issues while improving the consistency of the BETA-NEUTRAL book.

## Insights used
- strategy_mutation
- policy_bias
- turnover_optimization

## Concrete changes from the parent
1. **Implemented multi-horizon momentum (20/60/120 days) combined with cross-sectional ZSCORE to capture varied decay stages.** — Diversifying the look-back windows helps the factor capture both short-term reversals and long-term trends, improving the RankIC and ICIR as identified in the program insights.
2. **Replaced absolute FX trend with SIGN(DELTA(USDRUB, 60)) to capture structural regime shifts.** — Absolute trends in macro variables are often noisy and outlier-prone; using a sign-based regime indicator provides a more robust, stable filter for risk-on/risk-off regimes.
3. **Increased EMA smoothing span to 60 days and utilized rank-normalized abnormal volume.** — Increasing the span reduces signal churn (improving turnover efficiency) and rank-normalizing volume prevents illiquid outliers from skewing the signal, enhancing overall robustness.

