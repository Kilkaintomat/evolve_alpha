# Factor `8dba630d` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`3c1dc68e`; explore=`13eae233`; inspirations=`96d1b1f2`, `5b9de538`

## Why this mutation
I am combining microstructure VWAP-pressure with a regime-aware macro filter and a much longer persistence-enforcement window to address the high-turnover/low-persistence issues. By applying RANK to individual components before aggregation, I prevent the dominant 'gap' signal from washing out the other anomalies.

## Insights used
- [strategy_mutation][harmful][high]: Factor turnover is high (24.6) compared to the 0.983 autocorrelation target. The DECAYLINEAR(90) window is insufficient to suppress noise; increase the smoothing window to 150+ to reduce turnover costs.
- [strategy_mutation][harmful][high]: The RankIC is near-zero (0.0010). The combination of different mechanisms is washing out signals. Try applying RANK() to each component individually before combining them to ensure equal feature weighting.
- [parameter_tuning][beneficial][medium]: The microstructure component uses a simple VWAP ratio. Normalize this by the Parkinson range (High/Low) instead of 20-day return volatility to better capture intraday liquidity absorption.

## Concrete changes from the parent
1. **Replaced simple volatility-normalized VWAP pressure with a Parkinson-range-normalized liquidity divergence measure, and applied RANK to each signal component before aggregation.** — Normalizing by the Parkinson range provides a more stable liquidity-absorption signal than return volatility, while ranking components before combining ensures that no single noisy feature (like the overnight gap) dominates the composite signal.
2. **Increased the primary smoothing window from 90 to 180 bars and introduced a regime-aware macro-correlation filter.** — Increasing the DECAYLINEAR window directly addresses the high turnover regularizer penalty, while the regime-aware macro filter ensures that correlations are only weighted during periods of significant FX-driven volatility.

