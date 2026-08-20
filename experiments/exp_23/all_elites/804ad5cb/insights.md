# Factor `804ad5cb` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`22030d66`; explore=`dc60a4cc`; inspirations=`e76ae531`, `518b9a42`

## Why this mutation
This solution transitions from a high-churn price-only reversal (Parent 2) to a robust price-volume interaction mechanism. By using VWAP-relative price pressure and filtering with volume-to-float turnover ratios, we introduce microstructure-based anomalies that are distinct from standard momentum, while smoothing the signal with DECAYLINEAR to suppress turnover-driven noise.

## Insights used
- [strategy_mutation][beneficial][medium]
- [threshold_tuning][fragile][medium]
- [mechanism_design][beneficial][high]

## Concrete changes from the parent
1. **Implemented a microstructure-based signal using VWAP-divergence and liquidity-relative turnover weighting.** — VWAP-relative price pressure detects liquidity imbalances and microstructure frictions. Normalizing by turnover ensures the signal is backed by genuine liquidity rather than price noise, transferring away from high-churn MA-based signals.
2. **Applied DECAYLINEAR smoothing to the cross-sectional factor.** — Smoothing reduces signal turnover (reducing the penalty) and improves rank autocorrelation, addressing the high-churn failure mode of the parent strategy while improving IC decay horizons.

