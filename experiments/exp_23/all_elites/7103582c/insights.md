# Factor `7103582c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`35729aec`; explore=`69548b5d`; inspirations=`8cd9bb86`, `cb7fde20`

## Why this mutation
The current factor suffers from high signal turnover due to a responsive but noisy momentum-liquidity mechanism. I am introducing a Parkinson-range volatility scalar to refine the risk adjustment beyond simple standard deviation and extending the smoothing window to lower signal turnover, thereby improving the fitness score by reducing the turnover regularizer.

## Insights used
- [mechanism_mutation][beneficial][high]
- [turnover_optimization][rigid][high]
- [policy_bias_optimization][beneficial][medium]

## Concrete changes from the parent
1. **Integrated a Parkinson-range volatility scalar for risk-adjusted ranking.** — Replacing simple return-based standard deviation with the Parkinson range (High/Low) captures intraday volatility dispersion more accurately, which reduces signal noise and improves robustness across market regimes.
2. **Increased signal smoothing window (DECAYLINEAR) from 12 to 24 bars.** — Extending the decay window directly addresses high signal turnover (originally 40.8) by dampening daily oscillations, lowering the turnover regularizer penalty without sacrificing the underlying alpha signal.

