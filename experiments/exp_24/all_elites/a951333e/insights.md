# Factor `a951333e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4e2cc101`; explore=`085b49ad`; inspirations=`82651b54`, `63035557`

## Why this mutation
The signal turnover is currently too high (33.8) and the IC decay is too fast (12.1). I increased the signal smoothing (DECAYLINEAR to 200) to improve turnover regularizer impact and replaced the noisy regime mask with a more stable macro-beta filter against USDRUB to improve consistency.

## Insights used
- Signal turnover is 33.8, significantly higher than the ideal 10x range. Increase the DECAYLINEAR window from 80 to 200 to reduce rank volatility and improve the turnover regularizer impact.
- The regime_mask using tanh(mkt_ret / volatility) is neutral/noisy. Current fitness core is 2.098, but net_pnl is only 3.0. Replace regime_mask with a direct macro-beta filter against USDRUB or RUONIA instead of tanh-scaled market return.

## Concrete changes from the parent
1. **Increased signal persistence by lengthening the DECAYLINEAR smoothing window from 80 to 200 bars.** — High signal turnover (33.8) triggers a large penalty. Increasing the smoothing window reduces high-frequency churn and aligns the signal horizon better with the 252-bar recency weight used in fitness.
2. **Replaced the tanh-scaled market return regime mask with a macro-beta filter using USDRUB volatility.** — The previous regime mask was noisy and caused sharp, unproductive signal suppression. A macro-based filter provides a smoother, more structural regime adjustment that is less prone to local market noise.

