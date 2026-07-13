# Происхождение фактора ee92bbb7 (exp_11)

## Шаг 0: 1e390d2e (seed_48_rate_beta_cond)
- поколение: 1; fitness: 0.6146697121021167
- стартовый сид (initial_program)

## Шаг 1: 344e60bc
- поколение: 3; fitness: 0.8548124497188025
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: 1e390d2e, 937f3cd0
- обоснование LLM: I will synthesize macro-regime conditioning with individual price/macro behavior. By using a continuous trend of USDRUB (avoiding binary STEP/SIGN shifts) and applying it to a robustized, beta-residualized USD sensitivity (releasing the exporter/importer theme), we can capture structural MOEX premium dynamics with significantly lower turnover.
  - изменение: Replaced the binary SIGN-based regime indicator with a continuous, smooth scaled regime; specifically, normalized the USD trend using a rolling ZSCORE to avoid step-function flips.
  - изменение: Stabilized the stock sensitivity assessment by switching the REGBETA window to a robust, long-term 252-bar window and residualizing the returns against the market before computing sensitivity.

## Шаг 2: ca387389
- поколение: 4; fitness: 0.71321012313155
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: 344e60bc, 9e84c751
- обоснование LLM: This mutation preserves the slow and smooth USDRUB beta sensitivity approach of the parents (which shows exceptionally low style correlation) while conditioning the currency sensitivities on Brent crude oil dynamics. By interacting the dollar trend with the oil trend, we capture the classic Russian 'petroruble' regime-shift mechanism (exporters vs domestic names), and we resolve the lagging issue by shortening the REGBETA window to 126 bars and utilizing linear decay smoothing as highlighted in the program insights.
  - изменение: Shortened the rolling window for the USDRUB beta sensitivity matrix from 252 bars to 126 bars; specifically, reduced the REGBETA lookback to capture faster-shifting exporter USD dynamics.
  - изменение: Interacted the currency trend with Brent oil price trends (brent) to construct a joint 'petroruble' macro regime multiplier.
  - изменение: Replaced the final pre-ranking EMA smoothing with a post-ranking linear decay filter; specifically, applied DECAYLINEAR(RANK(factor), 30).

## Шаг 3: ee92bbb7
- поколение: 5; fitness: 3.2097501166367546
- архетип мутации: Approach Synthesis (модель google/gemini-3.5-flash)
- кроссовер, родители: ca387389, fdbf3d06
- обоснование LLM: We combine the low-turnover, high-performance structured trend tracking from Parent 2 with a stationary, macro-conditioned petroruble model inspired by Parent 1. By replacing the generic volume conditioning with a robust, macro-aligned petroruble overlay and utilizing defensive, long-window EMA/DECAYLINEAR smoothing, we significantly reduce turnover and capture a unique style niche (<0.33 style correlation) while preserving high predictive power.
  - изменение: Synthesized residual price trend momentum with stationary macro-conditioning regimes, replacing generic volume surges with multi-asset petroruble regime dynamics.
  - изменение: Implemented non-drift stationary ZSCORE on exogenous macro signals by dividing trailing differences by rolling standard deviations (TS_STD).
  - изменение: Unified slow-tempo smoothing using a combination of RANK and long-period EMA/DECAYLINEAR filters to enforce high rank autocorrelation.
