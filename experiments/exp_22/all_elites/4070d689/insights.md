# Factor `4070d689` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a5fa1a6c`; explore=`90e9050d`; inspirations=`b835550b`, `e6a2a78b`

## Why this mutation
I am combining the structural robustness of microstructure signals (Corwin-Schultz proxy) with the volatility-dampened momentum mechanism to simultaneously improve RankIC and lower signal turnover. This hybrid approach addresses the excessive inertia of the original factor while adding necessary cross-sectional diversity to reduce style clustering.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_shift][beneficial][high]
- [feature_engineering][beneficial][medium]

## Concrete changes from the parent
1. **Integration of Corwin-Schultz microstructure spread proxy to measure liquidity friction.** — Adding a liquidity-based signal decorrelates the factor from pure price-momentum, lowering style_max_corr and identifying stocks prone to short-term reversal due to friction.
2. **Volatility-normalized momentum scaling using inverse TS_STD.** — Normalizing by volatility avoids over-betting on high-volatility, low-quality stocks, which stabilizes the factor's performance across different market regimes.
3. **Shortening the trend lookback window from 60 to 30 bars.** — A 30-bar horizon is more reactive to current price behavior than a 60-bar window, improving the recency of the signal and reducing the lag that led to poor martin_recency.

