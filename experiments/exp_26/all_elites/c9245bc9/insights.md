# Factor `c9245bc9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`97245536`; explore=`9dd86ecb`; inspirations=`9325500d`, `b7a60a2a`

## Why this mutation
The refined strategy addresses high signal churn by replacing the 3-day EMA with a 20-day EMA and incorporating a Corwin-Schultz spread proxy to replace the volume-weighted Amihud, grounding the microstructure component in more robust friction estimation. We integrate a dividend-seasonality component to capture systematic pre-ex-dividend price anomalies, diversifying the alpha mechanism beyond pure trend/reversion.

## Insights used
- High signal turnover (31.5) and low rank autocorrelation (0.984) penalize fitness despite strong performance. The 20-day EMA smoothing is insufficient for current signal volatility.
- Amihud liquidity shock (turnover / abs(ret)) could replace the simple CS spread proxy to better distinguish between liquidity-driven drift and genuine microstructure friction.
- Introduce a dividend-seasonality component. Use the 252-day dividend sum to identify stocks approaching ex-dividend dates, which often show systematic price deviations not captured by the current trend-reversion blending.

## Concrete changes from the parent
1. **Increased signal smoothing from EMA(3) to EMA(20) to reduce annual turnover and improve rank autocorrelation.** — High turnover (92.7) was heavily penalizing the fitness function. Increasing the smoothing window reduces high-frequency noise and improves the consistency of the cross-sectional ranking.
2. **Replaced Amihud-weighted reversion with a Corwin-Schultz spread proxy.** — Amihud proxies focus on volume-based impact, whereas Corwin-Schultz uses daily high/low ratios to better identify actual bid-ask spreads, which are a more stable source of microstructure friction alpha.
3. **Added a dividend-seasonality component based on the trailing 252-day dividend yield.** — Dividend-paying stocks frequently undergo systematic price pressure/drift patterns before ex-dates. Integrating this as a feature adds a non-momentum, non-microstructure source of alpha, diversifying the style niche.

