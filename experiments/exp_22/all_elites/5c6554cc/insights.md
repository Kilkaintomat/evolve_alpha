# Factor `5c6554cc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ed89bdaa`; explore=`c9c913b3`; inspirations=`37ddcecd`, `94dd670d`

## Why this mutation
I am introducing a path-quality metric based on Parkinson volatility and adjusting the signal smoothing to balance responsiveness versus turnover regularizer costs. This addresses the identified fragility in recent momentum-heavy approaches by shifting mechanism focus toward microstructure-informed trend conviction.

## Insights used
- [strategy_mutation][harmful][high]
- [threshold_tuning][rigid][medium]
- [strategy_mutation][fragile][high]

## Concrete changes from the parent
1. **Replaced pure 126-day price momentum with a volatility-dampened trend quality metric.** — Pure price momentum is a saturated family. Dampening the trend by Parkinson volatility (high/low range) captures 'trend quality'—how much of the move is noise-free—improving robustness against regime-specific noise.
2. **Adjusted the DECAYLINEAR smoothing window from 30 to 20.** — An autocorrelation of 0.993 is too rigid, limiting responsiveness and IC decay. Reducing the window promotes slightly higher signal turnover in exchange for better IC retrieval as suggested by the plateauing fitness metrics.

