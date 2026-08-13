# Factor `3a694ac9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0cdffd80`; explore=`fa22de3e`; inspirations=`d6dca84c`, `8fefb0b8`

## Why this mutation
The current mechanism is too slow due to 20-day windows and heavy EMA smoothing. I am introducing a faster Corwin-Schultz spread proxy to capture transient liquidity anomalies and reducing the lookback windows to 5-10 days to increase agility, as suggested by the insights.

## Insights used
- The 20-day window for TS_CORR and price channel is likely too long for MOEX liquidity, causing the low RankIC. Reduce windows to 5-10 days to capture more transient alpha.
- B2 net PnL is negative (-0.5731) and Sharpe is poor (-1.227), indicating the factor fails to extract residual alpha. Replace the price-channel component with a microstructure measure like Corwin-Schultz spread.

## Concrete changes from the parent
1. **Implemented Corwin-Schultz spread proxy for microstructure-based alpha.** — Replacing price-channel position with a spread-based volatility proxy helps capture liquidity-demand shifts, which are more persistent than simple price-channel trends.
2. **Reduced smoothing window from 20 to 5 days, and signal correlation window from 20 to 5 days.** — Shortening the windows improves signal agility on MOEX, addressing the low RankIC and excessive autocorrelation (0.966) that contributes to poor tail performance.

