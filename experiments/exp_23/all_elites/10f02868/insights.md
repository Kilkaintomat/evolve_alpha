# Factor `10f02868` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fd5a3d45`; explore=`bb51fb4c`; inspirations=`692152ee`, `30e09f4d`

## Why this mutation
This model blends the high-fitness parent's momentum-based structure with the microstructure-aware VWAP-gap signal from the second archetype. By incorporating an Amihud liquidity filter and volatility-adaptive smoothing, we reduce churn and align the factor with quality-liquidity regimes.

## Insights used
- [strategy_mutation][beneficial][medium]
- [policy_bias_optimization][fragile][medium]
- [threshold_tuning][beneficial][low]

## Concrete changes from the parent
1. **Integration of an Amihud liquidity-weighted VWAP-reversal mechanism; specifically calculating (close/vwap - 1) weighted by the inverse of the Amihud ratio (abs_ret / value).** — This targets the harmful turnover of microstructure signals while ensuring that signals are executed in liquid regimes, directly addressing the low style-correlation and liquidity-quality requirements.
2. **Adaptive smoothing through a 20-day DECAYLINEAR filter applied to the combined macro-micro signal.** — Reducing signal churn (autocorrelation improvement) is necessary to mitigate the 0.0025 turnover penalty, moving from high-frequency noise towards medium-term alpha capture.

