# Factor `536697fa` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`0e482e67`; explore=`b965ddc5`; inspirations=`202d22cd`, `2bcc0764`

## Why this mutation
I am combining the microstructure signal from the parent with a new macro-tilt factor (Brent correlation) to reduce style correlation and improve drawdown management. By introducing a Parkinson-volatility-scaled liquidity penalty, I address the high signal turnover and improve rank consistency.

## Insights used
- strategy_mutation
- turnover_optimization
- feature_engineering

## Concrete changes from the parent
1. **Integrated a macro-tilt factor using the correlation of returns to Brent oil price changes.** — Diversifies the signal away from internal price-volume momentum, reducing the style_max_corr and broadening the source of alpha.
2. **Replaced the simple volatility scalar with a Parkinson-volatility-normalized Amihud-style liquidity penalty.** — Reduces signal noise in illiquid regimes and enhances tail-risk protection, directly targeting the high turnover found in the parent.
3. **Increased the primary smoothing window from 40 to 60 days.** — Lowers rank autocorrelation and reduces the turnover penalty, improving overall recency-weighted fitness.

