# Factor `6b40ef92` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a53b1fe3`; explore=`2dea3b9f`; inspirations=`9fd52545`, `63bde5f8`

## Why this mutation
The current mechanism suffers from high turnover and signal instability (low decay horizon). We are introducing a recursive EMA for better persistence and a volatility-adjustment layer to improve drawdown management, while replacing the noisy Parkinson denominator with a 20-day window to stabilize the trend component.

## Insights used
- High turnover (34.3) is significantly eroding fitness (0.086 penalty). Current DECAYLINEAR(252) smoothing is insufficient. Introduce stronger persistence by replacing simple decay with a recursive EMA shift.
- The martin_recency (-5.011) indicates poor drawdown management. Incorporate a volatility-adjustment layer (e.g., divide final signal by rolling 252-day return std) to penalize high-volatility names.
- The Parkinson volatility denominator in trend_consistency is noisy with min_periods=5. Increasing this window to 20 stabilizes the signal, reducing spurious entries in the top-10 long-only book.

## Concrete changes from the parent
1. **Implemented a recursive signal smoothing mechanism using a weighted combination of multiple EMA windows and a final decay-linear application.** — Simple decay-linear transforms can lead to rapid signal degradation; combining multiple persistence scales helps maintain information density while reducing turnover.
2. **Replaced the noisy 5-day Parkinson volatility window with a 20-day rolling window.** — Expanding the window provides a lower-variance normalization factor for trend consistency, reducing spurious entries in the ranking.
3. **Added a volatility-adjustment layer by dividing the final signal by the rolling 252-day return standard deviation.** — This penalizes high-volatility names directly in the signal generation process, improving the drawdown behavior (martin_recency) by favoring stable price paths.

