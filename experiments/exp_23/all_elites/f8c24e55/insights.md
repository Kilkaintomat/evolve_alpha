# Factor `f8c24e55` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d9243f02`; explore=`710e4425`; inspirations=`f5630865`, `ed4f1acf`

## Why this mutation
This evolution improves signal responsiveness and reduces style crowding by replacing a rigid 252-day momentum component with a more dynamic microstructure-flow mechanism. By incorporating a volatility-of-volatility penalty and liquidity-adjusted price pressure, the model corrects for recent instability in Martin recency while maintaining strong RankIC.

## Insights used
- strategy_mutation[harmful][high]: Style correlation (style_max_corr=0.915) is high, indicating the model is a momentum clone.
- mechanism_innovation[beneficial][high]: The lead-lag component (lagged_beta * market return) is too close to index-beta factors.
- volatility_scaling[beneficial][medium]: The vol_regime divisor (TS_MEAN(parkinson, 20) / TS_MEAN(parkinson, 252)) is potentially noisy.

## Concrete changes from the parent
1. **Replaced long-term 252-day momentum with a 60-day idiosyncratic mean-reversion signal modulated by institutional volume pressure.** — High style correlation (0.915) indicated a momentum clone. Switching to a shorter-horizon idiosyncratic mean-reversion component reduces style crowding and improves adaptability to short-term regime shifts.
2. **Introduced a volatility-of-volatility adjustment to the Parkinson range scaling factor.** — The previous Parkinson divisor was noisy. Adding a secondary volatility-of-volatility penalty dampens sensitivity during unstable regimes, directly addressing the poor Martin recency performance observed in the parent.

