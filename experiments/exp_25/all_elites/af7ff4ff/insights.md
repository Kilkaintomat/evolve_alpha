# Factor `af7ff4ff` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`2570b99c`; explore=`b1dcc58a`; inspirations=`3adc06e7`, `29172755`

## Why this mutation
The prior mechanism was overly sensitive and noisy, leading to high turnover and poor decay. By integrating exogenous macro-trends (USDRUB) and long-horizon price-range persistence (Corwin-Schultz spread proxy), we shift the mechanism toward structural anomalies and away from high-frequency noise, which should improve rank persistence and lower the turnover penalty.

## Insights used
- [strategy_mutation][harmful][high]: Current signal relies on a 6-bar correlation of rank-transformed price range and volume, causing high turnover (145.8) and poor IC decay (1.0). Mutation should switch to slower, decay-based mechanisms.
- [new_mechanism][beneficial][high]: Integrate liquidity-based metrics like Amihud or Corwin-Schultz spread estimates using high/low, as the current volume-price correlation signal yields negative RankIC (-0.0085).
- [policy_bias][beneficial][medium]: Factor autocorrelation (0.71) is too low for the provided turnover penalty. Introduce an EMA or decay-linear smoothing to force autocorrelation > 0.9 and reduce trading costs.

## Concrete changes from the parent
1. **Implemented a Corwin-Schultz spread proxy as a liquidity-risk factor, combined with macro-trend conditioning via USDRUB.** — Moving from high-frequency correlation to a structural liquidity measure (spread) makes the signal more robust to MOEX microstructure quirks and provides a structural reason for return differentials.
2. **Applied long-horizon DECAYLINEAR smoothing to the final alpha signal.** — Increasing the memory of the alpha signal forces the rank autocorrelation above 0.9, drastically reducing turnover costs and moving the signal out of the high-turnover noise regime.

