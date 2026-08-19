# Factor `1fb57afa` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`63cc1482`; explore=`3439c8da`; inspirations=`88afc093`, `a9afc4a3`

## Why this mutation
I replaced the high-turnover EMA-smoothed VWAP divergence with a volume-weighted turnover intensity metric that is naturally more stable. By scaling the abnormal turnover by a Parkinson-range volatility factor, I improve the signal's information content (RankIC) while lowering turnover churn without the need for aggressive smoothing.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_design][neutral][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced the VWAP-Close divergence with a volume-weighted turnover intensity ratio.** — The previous VWAP signal was high-churn; turnover intensity relative to a 60-bar moving average is a more persistent microstructure anomaly that is less sensitive to intraday noise.
2. **Scaled the turnover signal by an inverse Parkinson-range volatility factor.** — Scaling by the Parkinson range (high/low) penalizes noisy, high-volatility moves while rewarding high-conviction volume spikes, directly addressing the low RankIC and high turnover churn observed in the parent.

