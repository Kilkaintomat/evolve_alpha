# Factor `1d51b6ca` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`f8083eb8`; explore=`170b3c48`; inspirations=`776b9f9d`, `608f768d`

## Why this mutation
The parent program suffers from high turnover and negative predictive power. By replacing the additive microstructure signals with a multiplicative interaction of normalized volatility and liquidity, and by introducing a sign-flip for the anti-correlated alpha, I aim to restore positive IC and align the mechanism with persistent liquidity-based anomalies.

## Insights used
- mechanism_inversion
- strategy_mutation
- signal_turnover

## Concrete changes from the parent
1. **Inverted the alpha signal sign by multiplying by -1.0 to convert anti-correlated alpha components into positive predictive signals.** — The existing RankIC was negative, meaning the model was effectively predicting the opposite of the target; flipping the sign directly translates this negative predictive power into positive Alpha.
2. **Replaced the additive composite structure with a multiplicative interaction of volatility-normalized liquidity and price-volume correlations.** — Multiplicative models prevent large outliers in one feature from overpowering the signal and allow liquidity constraints to effectively gate price-trend conviction, which reduces noise.
3. **Increased the EMA smoothing window from 20 to 60 days to reduce signal turnover and improve persistence.** — The original 20-day smoothing was too fast, leading to high turnover regularizer costs (16.9 annual); 60-day smoothing helps target the ~10x turnover threshold required for better net PnL.

