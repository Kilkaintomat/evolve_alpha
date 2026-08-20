# Factor `94989bd8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1ba3e7c6`; explore=`929bf305`; inspirations=`d6a9c5f3`, `0599a098`

## Why this mutation
Increased the smoothing horizon to tackle excessive signal turnover while maintaining the robust microstructure features. Introduced a volatility-of-volatility measure to replace the high-correlation Amihud component, thereby improving stylistic independence and signal quality.

## Insights used
- Factor churn is high: signal_turnover_ann is 24.4, much higher than the target <10x. Increase smoothing window in DECAYLINEAR from 30 to 60-90 to stabilize ranks and reduce turnover costs.
- Amihud and CS spread are highly correlated with liquidity-driven style clusters. Reduce weight on Amihud (-0.3) in raw_signal and replace with a volatility-of-volatility measure to capture tail risk.
- The 60-day rolling window for CS spread and market EMA is rigid. Parameterize these windows or use multiple horizons (20, 60, 120) to capture diverse market regimes.

## Concrete changes from the parent
1. **Extended DECAYLINEAR smoothing window from 30 to 90 days across the signal pipeline.** — High turnover (24.4x) was penalized by the turnover regularizer. Increasing the smoothing horizon stabilizes the rank signal and reduces churn, directly improving net fitness.
2. **Replaced Amihud with a 20-day Parkinson range volatility-of-volatility proxy.** — Amihud was style-correlated and contributed to high turnover costs; replacing it with a vol-of-vol measure provides an orthogonal signal that captures tail risk and improves style diversification.
3. **Implemented multi-scale regime filtering using moving averages (20, 120 days).** — Static 60-day EMA filters are rigid. Using a spread between 20-day and 120-day EMAs allows for more nuanced regime identification, adapting better to longer-term market shifts.

