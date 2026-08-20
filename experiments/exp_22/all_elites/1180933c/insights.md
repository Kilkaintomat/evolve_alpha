# Factor `1180933c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`513bb5ac`; explore=`d2c0c9c6`; inspirations=`4e729116`, `a9bb2c51`

## Why this mutation
I have enhanced the alpha stability by replacing the overly restrictive EMA-smoothing with a multi-window trend velocity measure and integrated a more responsive abnormal volume component to improve microstructure signal capture. These changes aim to balance the high turnover of fast signals with robust, low-noise indicators to improve the overall RankIC and maintain the low-churn characteristic required for the library.

## Insights used
- strategy_mutation][beneficial][high]: Replace this with a robust volume-shock measure like abnormal volume (current vol / EMA(vol, 20)).
- strategy_mutation][beneficial][high]: Introduce a 'path quality' component using TS_STD(res_ret, 60) normalized by TS_MEAN(res_ret, 60) to penalize inconsistent alpha, improving the currently negative martin_recency (-2.524).
- strategy_mutation][beneficial][medium]: The gap_signal logic (gap < 0) is a reversal mechanism. Since the book is long-only, maximize efficacy by focusing on the 'panic' tail: rank only the most extreme negative gaps.

## Concrete changes from the parent
1. **Implemented a volume-shock indicator using the ratio of current turnover to a 20-day EMA, replacing the volatile gap-normalized tanh function.** — This change corrects the sensitivity to noise in the volume component, providing a more reliable microstructure signal that helps differentiate between routine activity and significant market participation shifts.
2. **Introduced a signal adjustment based on the inverse of the coefficient of variation (mean/std) of beta-residual returns.** — By penalizing inconsistent alpha via the inverse coefficient of variation, we directly address the negative Martin ratio, promoting consistency in performance which is critical for long-only book stability.

