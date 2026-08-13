# Factor `3a0fe2a0` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e37a0ef4`; explore=`19cd4722`; inspirations=`2b40791e`, `00063e26`

## Why this mutation
I am replacing the overly persistent DECAYLINEAR smoothing with a short-term EWMA to lower signal turnover and improve reactivity, fulfilling the harmful insight regarding rank_autocorr_raw. I am also introducing a Corwin-Schultz spread proxy to improve the liquidity capturing mechanism, addressing the missing microstructure components.

## Insights used
- [strategy_mutation][harmful][high]: The factor relies on a 40-bar DECAYLINEAR smoothing which results in an excessively high rank autocorrelation (0.994) and 18.1 signal turnover. Reduce the smoothing window or shift to a more reactive operator to improve ICIR.
- [mechanism_expansion][beneficial][high]: The VWAP pressure signal (c/vw - 1) is currently scaled by RANK(vol). Introduce higher-order microstructure features like the Corwin-Schultz spread (high/low ratios) to capture liquidity-based anomalies that are currently missing.

## Concrete changes from the parent
1. **Replaced DECAYLINEAR smoothing in favor of an EWMA operator to increase signal reactivity.** — High ranking autocorrelation (0.994) indicated the factor was too slow and penalized by the turnover regularizer. An EWMA with alpha=0.1 allows for faster adaptation to microstructure shifts while maintaining sufficient smoothness.
2. **Integrated a Corwin-Schultz spread estimator based on high/low price ratios.** — The previous pressure-only signal lacked direct liquidity-based microstructure information. The daily high/low ratio is a standard proxy for bid-ask spreads, which helps identify illiquid, high-cost names that underperform.

