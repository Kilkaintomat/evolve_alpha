# Factor `d2fa8420` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`8c3a7f3d`; explore=`22a1711b`; inspirations=`06d3619c`, `c91332cb`

## Why this mutation
I am shifting the focus towards a more robust mechanism by replacing volatile macro-binning with a smoother continuous signal and incorporating structural microstructure information (Parkinson Range) to replace standard volatility. This hybrid approach addresses the high turnover (turnover_reg) and poor IC stability while preserving the successful macro-conditioning intuition.

## Insights used
- [parameter_optimization][fragile][medium]: The macro_regime binary mask (1, -1) creates sharp, binary signal shifts. Replace with a continuous sigmoid centered on zero to smooth rank transitions and improve signal stability.
- [new_mechanism][beneficial][medium]: Integrate a microstructure proxy like the Parkinson range (high/low spread) to replace simple volatility. High range often indicates liquidity stress, which is distinct from price volatility.
- [strategy_mutation][beneficial][high]: Information horizon is short (31.6 bars). Introduce a longer-term trend component (e.g., 252-day slope) to improve recency-weighted Martin ratio and long-term signal persistence.

## Concrete changes from the parent
1. **Replaced binary macro regime triggers with a continuous sigmoid function (via tanh) to reduce signal noise.** — Binary masks induce massive portfolio churn at regime thresholds. A smooth sigmoid allows for gradual participation adjustments, lowering turnover costs while maintaining macro sensitivity.
2. **Implemented Parkinson Range-based risk scaling instead of 60-day standard deviation.** — Standard volatility (std) is sensitive to price levels and outliers. Parkinson range (high/low) more accurately captures intrinsic intraday liquidity risk, which improves the quality of the cross-sectional weightings.
3. **Added a 252-day price slope trend component to the ranking mechanism.** — The information horizon was too short. A long-term trend component anchors the signal, helping the factor maintain persistence during mid-term market cycles, which directly aids the RankIC stability.

