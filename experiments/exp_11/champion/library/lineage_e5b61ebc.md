# Происхождение фактора e5b61ebc (exp_11)

## Шаг 0: ab765cab (seed_6_high_52w)
- поколение: 1; fitness: 2.9993049973874806
- стартовый сид (initial_program)

## Шаг 1: 6dc02586
- поколение: 2; fitness: 2.6490322887315734
- архетип мутации: Approach Synthesis (модель google/gemini-3.5-flash)
- кроссовер, родители: ab765cab, 2fe60304
- обоснование LLM: We combine the anchoring mechanism of the 52-week high (Parent 1) with the volume flow insights from OBV and resistance-breakout dynamics (Parent 2). To satisfy the critical guidelines, we drastically reduce signal turnover and market exposure by applying smoothing and beta-residualization.
  - изменение: Formulate a volatility-adjusted proximity to the rolling maximum price (52-week high) using volume-weighted average price (vwap) to highlight true support levels; specifically dividing the distance to high by rolling standard deviation of returns.
  - изменение: Beta-residualize the returns or prices used in the momentum/anchoring calculation to remove market-wide regime biases.
  - изменение: Apply a linear decay or exponential moving average (EMA) smoothing to the raw proximity signal before the cross-sectional ranking to lower daily portfolio rebalancing turnover.

## Шаг 2: 9d4a4e97
- поколение: 4; fitness: 1.3129841894842793
- архетип мутации: Approach Synthesis (модель google/gemini-3.5-flash)
- кроссовер, родители: 6dc02586, 9e84c751
- обоснование LLM: We synthesize the highly predictive beta-residual 52-week high distance from Parent 1 with the macroeconomic currency-regime conditioning of Parent 2. By scaling the stock-specific residual momentum by its sensitivity to the USDRUB trend (or the trend itself), we target a macro-conditioned momemtum regime that dynamically tilts toward exporters when USDRUB is in an upward trend. To ensure extremely low turnover while avoiding signal delay, we smooth the structural ranking rather than the raw component signals.
  - изменение: Synthesized residual 52-week high distance momentum with macro currency-regime conditioning; specifically, scaled the residual proximity to its rolling max by the stock's rolling sensitivity to USDRUB change times the major USDRUB trend direction.
  - изменение: Replaced pre-ranking EMA smoothing with post-ranking lineally decaying signal combination; specifically, combined structural factor ranks and applied a DECAYLINEAR(RANK(factor), 20) to maintain crisp cross-sectional contrast without sacrificing low turnover.
  - изменение: Integrated a rolling volume surge multiplier into the residual momentum path to confirm breakout validity; specifically, scaled the residual maximum proximity by the ratio of current volume to its 63-day mean.

## Шаг 3: 80cce410
- поколение: 5; fitness: 1.6802136991795276
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: 9d4a4e97, ca387389
- обоснование LLM: This mutation preserves the highly unique, low-correlation macro-conditioned structure of Parent 2 while incorporating the robust residual price trend ideas from Parent 1. We resolve the high-turnover drag of both parents by increasing the DECAYLINEAR smoothing window to 50, and stabilize components using proper ZSCORE transformations as guided by the insights.
  - изменение: Standardized the sub-signal components with cross-sectional ZSCORE to prevent rank distortion when combining structural momentum and macro alignment variables.
  - изменение: Increased the DECAYLINEAR smoothing window on the final ranked signal from 20/30 up to 50.
  - изменение: Integrated the low-correlation commodity/currency macro regime model with a stabilized residual-price proximity-to-high breakout metric.

## Шаг 4: 9886e236
- поколение: 7; fitness: 1.8939968484886873
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: 80cce410, 6ea0e8d4
- обоснование LLM: We combine the outstanding performance of Parent 1 (fitness 1.68, high recency RankICIR 1.78) with strategic improvements to scale distortions and turnover management. We resolve the scale mismatch in Parent 1 by standardizing the residual returns before computing the cumulative price paths, and we extend the smoothing window to lower transaction costs, directly targeting the 'scale_mismatch' and 'decay_tuning' insights.
  - изменение: Standardize residual returns by rolling volatility before accumulating them; specifically divide the raw residual return by its rolling standard deviation.
  - изменение: Expand the final linear decay smoothing window from 50 to 65 days to reduce execution costs.

## Шаг 5: 175de0c6
- поколение: 9; fitness: 2.1611759280498606
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: 9886e236, 45653b49
- обоснование LLM: Combining the robust, high-performance compounding price path from Parent 1 (which achieved a fitness of 1.894) with the insights suggesting we decompose returns to avoid smoothing leakage and use turnover rather than raw volume. By shifting smoothing filters to raw components prior to ranking, we preserve cross-sectional contrast while preventing statistical distortion.
  - изменение: Replaced raw volume surges with share turnover to standardize liquidity across varying market caps, and smoothed features individually prior to cross-sectional ranking to avoid signal smearing.

## Шаг 6: 9594c503
- поколение: 10; fitness: 1.7845113029064608
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: 175de0c6, 2fe60304
- обоснование LLM: I will synthesize Parent 1's highly effective market-residualized price path construction with a novel volume/liquidity interaction. By decomposing price changes into overnight and intraday components and scaling by a robustly smoothed turnover measure, we can achieve low turnover and target independent anomalies while keeping the signal slow and smooth.
  - изменение: Decomposed daily returns into overnight gap and intraday trend paths to build a cleaner and more distinct multi-horizon structural breakout signal.
  - изменение: Substituted the raw turnover surge divisor with a robust rolling 90-bar window and smoothed the macro alignments using longer EMAs to decrease signal churn.

## Шаг 7: e5b61ebc
- поколение: 11; fitness: 1.8977453362866135
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: 9594c503, 0a5f745f
- обоснование LLM: I will synthesize the structural macro-regime alignment logic from Parent 1 with the robust beta-residualized path and liquidity metrics of Parent 2. To resolve the key weakness identified in Parent 1's insight [macro_alignment_bias], I will replace the incorrect cross-sectional ZSCORE on the 1D macro series with a proper rolling time-series ZSCORE. Additionally, to exploit the unused overnight gap returns from Parent 1, I will decompose the price path and condition our liquidity/friction breakout signal to operate on both intraday and overnight segments.
  - изменение: Replaced incorrect cross-sectional ZSCORE on 1D macro time series with rolling time-series standardization to prevent index misalignment.
  - изменение: Integrated overnight gap return dynamics alongside intraday dynamics to build a more complete price-impact and volume-conditioned friction signal.
  - изменение: Extended the final DECAYLINEAR smoothing window from 50 to 75 bars to reduce transaction-driven turnover drag.
