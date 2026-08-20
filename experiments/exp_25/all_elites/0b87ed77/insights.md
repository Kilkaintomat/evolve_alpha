# Factor `0b87ed77` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`23ee227e`; explore=`32f7d33e`; inspirations=`1b347e06`, `a23ea9e0`

## Why this mutation
This mutation preserves the liquidity-scaled volatility mechanism from the successful parent while introducing a macro-conditioned tilt and replacing the deprecated price-shift momentum with an overnight gap mechanism. By smoothing the signal and conditioning on the market environment, we aim to improve RankICIR and reduce turnover regularizer impact.

## Insights used
- [strategy_mutation][harmful][high]: The factor relies on a 20-day price shift which is deprecated as a standard momentum signal. Replace with an interaction between overnight gap and intraday returns to improve signal differentiation.
- [strategy_mutation][fragile][high]: RankICIR (0.092) is low despite positive net PnL. The signal lacks consistency across market regimes. Integrate a macro-conditioned tilt (e.g., USDRUB or Brent trend) to improve robustness.
- [parameter_tuning][rigid][medium]: Current signal turnover (14.5) is high, leading to significant fitness drag from the 0.0025 turnover regularizer. Increase DECAYLINEAR windows from 60 to 120-252 to slow the ranking and reduce churn.

## Concrete changes from the parent
1. **Replaced short-term price momentum with an overnight gap-return interaction.** — Replacing a brittle 20-day shift with an overnight gap signal (open/close) captures microstructure mean-reversion, which differentiates the signal from standard momentum clones.
2. **Introduced a macro-regime tilt using USDRUB trend.** — Conditioning the factor on the USDRUB trend provides the model with market-regime awareness, enhancing consistency across different macro environments and addressing the low RankICIR observed in the parent.
3. **Extended signal smoothing window.** — Increasing the DECAYLINEAR window from 60 to 150 bars reduces signal noise and rank churn, which lowers the turnover regularizer drag and improves signal persistence for the long-only book.

