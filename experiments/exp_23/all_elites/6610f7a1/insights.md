# Factor `6610f7a1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e788db0b`; explore=`8b9d3c7a`; inspirations=`cf3d1828`, `c34d2b0e`

## Why this mutation
I am hybridizing the high-performing momentum core with the structural novelty of microstructure anomalies, while replacing the noisy 1-day price-gap mechanism with a stable daily reversal component. This approach addresses the high turnover penalty by smoothing the signal with a decay-linear operator and incorporating a volatility-adjusted liquidity measure to ensure long-term sustainability.

## Insights used
- The current liquidity proxy (momentum/volume) is highly correlated with price momentum (style_max_corr 0.76). Introduce a nonlinearity or interaction with turnover ratio to reduce style overlap.
- Factor autocorrelation (0.959) is very high, leading to high turnover regularizer (0.061). Shorten the DECAYLINEAR window from 20 to 10 or 12 to capture faster signal decay without increasing costs.
- The signal ignores daily return dispersion (Parkinson range). Incorporate high/low ratio or log(high/low) to measure volatility beyond simple TS_STD of returns.

## Concrete changes from the parent
1. **Integrated an inverse Parkinson-volatility scaling factor to dampen exposure during high-stress periods and improve risk-adjusted quality.** — Volatility-adjusted signals are more robust than raw momentum, as they prevent high-volatility regimes from overwhelming the signal and improve the consistency of returns.
2. **Incorporated a short-term reversal component using return-sign interaction to balance the persistence of the 20-bar momentum signal.** — Combining trend-following and mean-reversion anomalies creates a more balanced factor that is less prone to sudden reversals and improves overall signal decay resilience.
3. **Reduced the smoothing window from 20 to 12 days to capture information faster while maintaining sufficient signal persistence to keep turnover costs manageable.** — Shortening the window improves the signal's decay horizon, ensuring the factor remains responsive to new market information without triggering excessive churn.

