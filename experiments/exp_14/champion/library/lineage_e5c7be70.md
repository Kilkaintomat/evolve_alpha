# Происхождение фактора e5c7be70 (exp_14)

## Шаг 0: 6f98cdbb (seed_34_vol_of_vol)
- поколение: 1; fitness: 6.388013180375789
- стартовый сид (initial_program)

## Шаг 1: e5c7be70
- поколение: 2; fitness: 7.018044379301823
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: 6f98cdbb, e3dc9d1d
- обоснование LLM: This model blends the robust, low-style-correlation volatility-of-volatility mechanism from Parent 1 with the intraday path quality insight from Parent 2. By replacing raw close-to-close standard deviation with a Parkinson range-based estimate of daily volatility (using high/low prices), we capture intraday extreme movements. We then measure the volatility of this range volatility using a slower, smoother window (80 days) to significantly curb turnover costs.
  - изменение: Replaced raw return close-to-close realized volatility with Parkinson high-low range-based volatility proxy.
  - изменение: Lengthened the lookback window for Volatility of Volatility and applied a longer normalization window to reduce portfolio turnover.
