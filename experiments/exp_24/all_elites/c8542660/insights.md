# Factor `c8542660` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`61dbcde5`; explore=`b51463ef`; inspirations=`91914eac`, `8f7f325a`

## Why this mutation
Acting on the insights to reduce excessive turnover and improve signal stability, I replaced the high-turnover EMA with a more robust, liquidity-weighted decay mechanism. I also integrated a volatility-term structure feature to dynamically throttle exposure during market stress, addressing the negative Martin_recency and drawdown issues observed in parent programs.

## Insights used
- [strategy_mutation][beneficial][high]: Turnover is high (92.3). The current autocorrelation penalty (subtracting 0.2*RANK(TS_CORR)) is insufficient. Increase the weight of the signal smoothing or use a more persistent decay mechanism to reduce churn.
- [strategy_mutation][beneficial][high]: The Martin ratio is negative, implying drawdown risk. Integrate a volatility-term structure feature (e.g., ratio of short-term to long-term Parkinson range) to dynamically throttle signal exposure.
- [strategy_mutation][beneficial][medium]: Microstructure positioning signal (range_pos) is currently ZSCORED. Introduce an interaction with 'turnover' (volume/shares) to weight the signal by conviction, potentially boosting RankIC (0.0122).

## Concrete changes from the parent
1. **Integrated a liquidity-weighted volatility-term structure scaler to dynamically throttle signal exposure based on relative price stability.** — This replaces noisy, static volatility dampeners with a ratio-based approach (short vs long-term range), which adaptively scales signal strength based on the volatility regime, directly targeting the high drawdown risk and negative Martin_recency metrics.
2. **Replaced simple signal EMA with a conviction-weighted decay mechanism using turnover-based interaction.** — By weighting the range-positioning signal by turnover, we prioritize high-conviction trades over retail noise; combined with a longer DECAYLINEAR, this significantly reduces signal churn and associated turnover costs.

