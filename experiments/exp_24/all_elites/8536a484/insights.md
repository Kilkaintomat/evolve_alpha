# Factor `8536a484` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fef4f9b8`; explore=`1ba3e7c6`; inspirations=`d6a9c5f3`, `0599a098`

## Why this mutation
I am addressing the signal stagnation identified by the high rank autocorrelation (0.996) by reducing the DECAYLINEAR window from 140 to 60 days, while softening the regime filter to allow for more nuanced participation. By introducing a path quality metric based on trend consistency (RSQUARE_T), I am diversifying the signal mechanism away from purely liquidity-based indicators which showed poor consistency in recent regimes.

## Insights used
- [strategy_mutation][beneficial][medium]: The factor uses DECAYLINEAR(140) for smoothing, resulting in a very high rank autocorrelation (0.996). While low turnover is good, the signal may be overly stagnant. Shift toward faster response.
- [threshold_tuning][rigid][medium]: The regime filter uses a tanh(10 * diff) function. The 10 multiplier might be too aggressive, causing binary-like regime switches. Try reducing the slope parameter to 5 to allow more nuanced market participation.
- [mechanism_introduction][beneficial][medium]: Current components rely on standard liquidity and volatility. Introduce a 'path quality' metric based on trend consistency (e.g., RSQUARE_T(close, 20)) to replace or combine with distance-to-low.

## Concrete changes from the parent
1. **Increased signal responsiveness by reducing the smoothing window and softening the regime filter; decreased DECAYLINEAR from 140 to 60 and reduced tanh multiplier from 10 to 5.** — High rank autocorrelation indicated an overly stagnant signal; shorter windows allow the alpha to capture more recent market information, while a gentler tanh slope prevents premature binary regime switching.
2. **Integrated an RSQUARE_T-based trend consistency metric as a path quality indicator.** — Standard liquidity metrics capture friction but do not distinguish between noisy and trending regimes; adding trend consistency helps filter for higher conviction price movements.

