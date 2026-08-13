# Factor `9dad1680` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`70c33364`; explore=`170fdc57`; inspirations=`6d9182ad`, `0187c9dd`

## Why this mutation
Acting on high turnover and low autocorrelation, I shifted to a more responsive mechanism by replacing 252-day lookbacks with 40-day DECAYLINEAR windows, which better aligns with the recency-weighted RankICIR improvement target. I also introduced an overnight gap component and dampened the volatility scaling to reduce rank jitter, directly addressing the volatility mechanism instability.

## Insights used
- [turnover_optimization][harmful][high]
- [volatility_mechanism][fragile][medium]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Shortened lookback windows for trend and liquidity signals to 40-day DECAYLINEAR; specifically reduced lookbacks from 252d to 40d.** — High turnover (170.6) was penalizing fitness; shortening windows improves signal responsiveness and reduces churn, which should improve rank autocorrelation and reduce turnover costs.
2. **Replaced the Parkinson volatility-based denominator with a simpler volatility-dampener using 20-day Parkinson range.** — The original 252d/126d Parkinson division was introducing rank jitter; a simpler, multiplicative dampener reduces outliers and stabilizes cross-sectional rankings.
3. **Integrated an overnight gap component (open/close) into the composite signal.** — Diversifying signal inputs with idiosyncratic microstructure data (gaps) captures information not present in long-term momentum, aiding in style diversification.

