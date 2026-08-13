# Factor `53866803` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1ede1b1d`; explore=`a9a4a7c6`; inspirations=`4dff1208`, `1fe090bb`

## Why this mutation
I am introducing a rank-based residual interaction to address the weak performance of the macro-trend and the high signal turnover. By applying ZSCORE to individual signal components before combination and incorporating a rolling 30-day volatility filter, the factor becomes more robust to cross-sectional outliers.

## Insights used
- The alpha construction assumes linear interaction (vwap_spread * amihud). Replacing raw multiplication with rank-based combination (RANK(spread) * RANK(amihud)) could improve robustness to outliers and scale.
- The macro-trend integration (USDRUB) provides a weak signal (rank_ic=0.0084). Mutation agent should replace the linear USDRUB trend with a non-linear regime detector like volatility-regime switching (e.g., using current volatility vs long-term mean).
- Martin Ratio is negative (-4.117), indicating poor tail-risk management. The factor lacks protection against market crashes. Mutation agent should add a skewness filter or a volatility-capping mechanism to the final ZSCORE.

## Concrete changes from the parent
1. **Replaced linear multiplication of non-stationary signals with rank-based combination and added a volatility regime filter.** — Linear signals like USDRUB delta are prone to noise; normalizing via ranks ensures cross-sectional stability, while a volatility-regime filter prevents the strategy from over-committing during high-volatility market crashes (improving Martin Ratio).
2. **Shortened smoothing windows from 60 days to 30 days.** — The 60-day window was too rigid, causing the factor to miss rapid market regime shifts. Reducing to 30 days balances responsiveness with the need for low turnover.

