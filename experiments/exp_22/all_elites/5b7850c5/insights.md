# Factor `5b7850c5` — how the LLM arrived at it

**Mutation archetype:** Hybrid: Guided Innovation and Structural Optimization

**Parents:** exploit=`90e4a5c8`; explore=`569b87b3`; inspirations=`487ad80f`, `88784162`

## Why this mutation
I have significantly increased the signal smoothing window to reduce turnover costs and improve persistence, acting on the insight that the current signal was too reactive. I also replaced the noisy macro-trend with a more stable, volume-price interaction mechanism to better exploit liquidity-driven institutional flows while maintaining a higher-confidence, lower-turnover ranking.

## Insights used
- The signal turnover (100.0) is excessive, severely penalizing fitness. The 10-bar DECAYLINEAR smoothing is insufficient for stabilization.
- Introduce a correlation between price change and volume flow as a new mechanism to exploit liquidity-driven institutional entry/exit patterns.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 10 to 42 bars to improve signal persistence and significantly lower turnover.** — High turnover metrics suggested the signal was reacting to microstructure noise rather than structural alpha; increasing the window anchors the signal to longer-term trends.
2. **Replaced the noisy 10-bar USDRUB trend with an OBV-style volume-price correlation signal.** — USDRUB trend conditioning was detrimental to performance, whereas volume-price flow is a robust mechanism for tracking institutional accumulation and liquidity-driven price discovery.

