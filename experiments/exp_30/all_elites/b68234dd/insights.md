# Factor `b68234dd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3439c8da`; explore=`ee04f8aa`; inspirations=`88afc093`, `57160801`

## Why this mutation
This evolution replaces the noisy, high-turnover sum-based momentum with a liquidity-adjusted, decay-weighted mechanism to stabilize signal churn. By incorporating Parkinson range volatility as a scale factor, we neutralize the impact of intraday noise while focusing on structural liquidity anomalies identified in the lineage.

## Insights used
- The signal turnover is extremely high (841.4), destroying fitness. Replace the EMA(20) with a stronger low-pass filter or use DECAYLINEAR to enforce lower signal churn.
- The signal is too reactive. Incorporate a rolling Parkinson range (high/low) as a denominator to scale the signal by intraday volatility, reducing noise in the cross-section.
- Introduce a liquidity-adjusted reversal mechanism. Use Corwin-Schultz spread estimates or Amihud ratio to condition the momentum, as the current liquidity tilt is insufficient for predictive power.

## Concrete changes from the parent
1. **Implemented a liquidity-adjusted price pressure signal using the VWAP-Close divergence scaled by the Parkinson volatility range.** — Parkinson range (high/low) provides a more robust estimate of intraday volatility than simple price ranges; scaling by this denominator dampens noise during volatile periods, improving the RankIC stability.
2. **Replaced simple EMA smoothing with DECAYLINEAR to enforce a more persistent signal decay.** — The previous EMA(20) was too reactive, contributing to high turnover. DECAYLINEAR provides a more controlled information horizon, significantly reducing annual signal turnover.

