# Factor `8baa777a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`716cb3e1`; explore=`fff1818e`; inspirations=`79743b89`, `eb086e5c`

## Why this mutation
The previous mechanism suffered from extreme turnover due to short-term signal components and a lack of macro-regime awareness. I have introduced a macro-regime filter using USDRUB volatility and smoothed the trend component further to address the turnover penalty while retaining the high IC potential identified in the lineage.

## Insights used
- The signal turnover (126.2) is too high, leading to excessive trading costs (0.316 penalty). Increase the EMA/DECAYLINEAR window lengths to smooth the factor and improve rank_icir_recency stability.
- The current factor combines momentum and micro-reversion but misses macro-regime conditioning. Introduce USDRUB/Brent correlation filtering to adjust factor sensitivity during high-volatility macro regime shifts.

## Concrete changes from the parent
1. **Increased smoothing windows for the primary trend component and integrated a macro-volatility gate.** — Expanding the DECAYLINEAR window from 120 to 200 days significantly reduces signal churning and turnover costs. The addition of a USDRUB-volatility based gate filters out high-risk regimes where momentum signals often fail, addressing the high turnover regularizer.
2. **Replaced simple ZSCORE arithmetic with SIGNEDPOWER on components.** — Using SIGNEDPOWER(x, 0.5) amplifies the signal tails and makes the factor less sensitive to extreme outliers, which enhances performance for the short-leg of the beta-neutral book by making the ranking more stable at the margins.

