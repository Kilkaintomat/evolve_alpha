# Происхождение фактора 4b4bf476 (exp_12)

## Шаг 0: e9b1c0f0 (seed_60_alpha006_slow)
- поколение: 1; fitness: -1.0763798646728742
- стартовый сид (initial_program)

## Шаг 1: c28d2944
- поколение: 3; fitness: 3.899256938329067
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: e9b1c0f0, 5791dbb6
- обоснование LLM: Combining Parent 2's high-performing multi-horizon VWAP framework with insights from Parent 1's quiet accumulation theory. We reduce the high turnover and strong style correlation of Parent 2 by applying TS_RANK to both the volume surge and the overnight gaps, transforming raw ratio multipliers into bounded, smooth rank modifiers.
  - изменение: Replaced the raw volume surge multiplier with a rolling temporal rank of the volume ratio to eliminate extreme outlier distortions; specifically wrapped the ratio of volume to its 120-day mean in a 60-day TS_RANK.
  - изменение: Introduced an overnight gap component based on the difference between the current open and the prior close, smoothed via a rolling mean and cross-sectionally ranked, to condition the trend direction; specifically multiplied trend deviations by the sign of the 21-day average open-to-prior-close gap.

## Шаг 2: 4b4bf476
- поколение: 6; fitness: 5.912313377585542
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: c28d2944, 216b74fb
- обоснование LLM: This mutation applies Guided Innovation by preserving the highly successful volume-conditioned residual trend framework of the parents while introducing homoscedastic scaling of residual returns and a Parkinson range volatility path-quality filter. Homoscedastic scaling prevents high-volatility regimes from dominating the trend signal, and the Parkinson volatility filter dampens signals during choppy, high-noise environments. Additionally, we revert the intra-loop normalizer from ZSCORE back to cross-sectional RANK to restore rank-order robustness, and tune the final EMA smoothing parameter to 50 days to optimize the turnover-performance trade-off.
  - изменение: Replaced raw cumulative sum of residual returns with homoscedastically normalized cumulative sum; specifically standardizing residual returns by their rolling 60-day standard deviation before cumsumming to avoid volatility-induced magnitude distortions.
  - изменение: Introduced Parkinson range volatility as a trend path quality filter; specifically computing the Parkinson high-low log ratio over 20 days and using its inverse rank to weight the signal.
  - изменение: Reverted the intra-loop signal normalization from ZSCORE to cross-sectional RANK.
  - изменение: Optimized the overnight gap calculation by using percentage return and reducing the smoothing window to 21 days.
  - изменение: Tuned the final smoothing window to a 50-day EMA.
