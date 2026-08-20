# Factor `1232d049` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0ec47482`; explore=`4209b828`; inspirations=`d9f9c6ef`, `4c274e5f`

## Why this mutation
I am addressing excessive signal turnover and regime-inconsistency by introducing a multi-scale decay mechanism (blending 20d and 90d components) and replacing the rigid path-quality filter with a more robust Parkinson-range volatility suppression. This hybrid approach preserves the momentum-reversal core while improving adaptive responsiveness to short-term microstructure shifts.

## Insights used
- The current signal uses a 126d trend and 20d reversal. High signal turnover (140.2) indicates excessive churn. Increase EMA windows or use decay-linear weights to slow signal turnover and reduce turnover_reg.
- Martin_recency is negative (-3.04), indicating poor consistency across time blocks. The factor performs inconsistently. Introduce regime-switching logic based on RUONIA or USDRUB trends to improve cross-regime stability.
- The vol_penalty (RANK of vol_of_vol) has a negative weight (-0.1). High vol-of-vol often precedes regime shifts. Increase this weight to better filter out unstable, high-risk names.

## Concrete changes from the parent
1. **Implemented multi-scale decay by blending 20d and 90d trend components.** — Blending scales allows the signal to capture both persistent structural trends (90d) and opportunistic short-term shifts (20d), reducing over-reliance on a single lookback period and improving signal stability.
2. **Replaced simple standard deviation filters with Parkinson-range volatility suppression.** — Parkinson range (high/low) provides a more robust estimator of daily volatility than return std dev, better identifying high-risk lottery names and reducing tail-risk drawdowns.
3. **Added a RUONIA-based trend regime interaction term.** — Including macro-context (RUONIA) allows the strategy to dampen or amplify signals depending on prevailing risk-free rate trends, addressing the observed regime-inconsistency.

