# Factor `8d8c615c` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`06c098c4`; explore=`691f2b36`; inspirations=`e1fdc0ed`, `c66cb8ce`

## Why this mutation
This evolution refines the existing momentum-microstructure signal by adding a cross-sectional liquidity rank component to dampen the impact of illiquid names, while simultaneously smoothing the momentum signal with an EWMA-based decay structure. These adjustments target the high turnover and liquidity volatility observed in the lineage, aiming to enhance the RankICIR by reducing noise and improving signal persistence.

## Insights used
- Factor turnover is high (112.1) relative to autocorrelation (0.611), leading to a high regularizer penalty (0.280). Shift towards a slower signal by increasing DECAYLINEAR windows or adding EWMA smoothing.
- The Parkinson volatility component is currently scaled by a rolling median FX vol. Try using a cross-sectional volatility cross-rank to normalize risk rather than time-series scalars that might be regime-noisy.

## Concrete changes from the parent
1. **Implemented cross-sectional RANK-based liquidity weighting and enhanced momentum smoothing using EWMA.** — Replacing time-series scalars with cross-sectional ranks reduces sensitivity to market-wide regime noise, while EWMA smoothing on the momentum component provides a more responsive yet stable trend signal, directly addressing the turnover and autocorrelation imbalance.

