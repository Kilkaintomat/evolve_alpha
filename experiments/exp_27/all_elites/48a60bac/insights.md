# Factor `48a60bac` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8081b371`; explore=`763e32c7`; inspirations=`2688ab59`, `81ec65e2`

## Why this mutation
The existing factor is too reliant on slow momentum, leading to high autocorrelation and style crowding. I replaced the 252-day momentum with a combination of a 5-day microstructure reversal (to capture short-term mean reversion) and a robust Parkinson-volatility-scaled intraday drift, reducing style correlation while increasing responsiveness for the beta-neutral book.

## Insights used
- strategy_mutation [beneficial] [high]: The current factor is a heavy momentum clone (style_max_corr=0.972). The mechanism relies on redundant 252-day residual momentum and 10-day price pressure. Mutation must replace these with non-momentum features to reduce crowding.
- threshold_tuning [rigid] [medium]: Factor autocorrelation is 0.998, indicating extremely slow turnover. While this avoids costs, it limits information capture (ic_decay_horizon_raw=40). Reducing the 60-day DECAYLINEAR smoothing window will improve signal responsiveness.
- new_mechanism [beneficial] [high]: Introduce a 'high-low' range volatility factor (Parkinson volatility) to contrast with the current volume-based Amihud proxy. Diversifying the data usage will likely lower the style_max_corr (0.612).

## Concrete changes from the parent
1. **Replaced the 252-day momentum component with a short-dated 5-day microstructure reversal.** — Moving from a long-horizon momentum signal to a short-horizon reversal reduces style-crowding and increases the responsiveness of the factor to mean-reverting microstructure inefficiencies.
2. **Integrated Parkinson volatility for scaling rather than simple volatility, and reduced the DECAYLINEAR smoothing from 60 to 20 days.** — Parkinson volatility provides a more robust estimate of true price range than standard return-based volatility, and reducing the smoothing window addresses the sluggish signal turnover identified in the lineage.

