# Factor `fda7a7b9` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`90e4a5c8`; explore=`569b87b3`; inspirations=`487ad80f`, `29797602`

## Why this mutation
The current model suffers from excessive signal turnover and poor consistency due to noisy short-term inputs and regime-blind macro-conditioning. By replacing the unstable 10-bar USDRUB trend and high-churn 10-bar smoothing with a 42-bar decay and a volume-price divergence mechanism (OBV-style), we stabilize the ranking and reduce regularizer costs.

## Insights used
- The signal turnover (100.0) is excessive, severely penalizing fitness. The 10-bar DECAYLINEAR smoothing is insufficient for stabilization. Increase smoothing windows to 21 or 42 to reduce churn and improve RankIC stability.
- Introduce a correlation between price change and volume flow as a new mechanism to exploit liquidity-driven institutional entry/exit patterns.

## Concrete changes from the parent
1. **Increased signal smoothing from 10 to 42 bars using DECAYLINEAR to lower rank autocorrelation.** — High turnover costs are currently the primary drag on fitness. Increasing the smoothing window forces the mechanism to favor persistent alpha over noise-driven churn, improving RankICIR stability.
2. **Replaced short-term USDRUB slope with an OBV-style volume-price divergence factor.** — Integrating volume with price direction identifies institutional accumulation/distribution patterns, providing a more robust and unique mechanism than macro-regime filters which proved noisy and harmful.

