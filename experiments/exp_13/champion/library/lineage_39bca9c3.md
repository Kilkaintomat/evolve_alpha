# Происхождение фактора 39bca9c3 (exp_13)

## Шаг 0: 0f41ba13 (seed_22_price_ma)
- поколение: 1; fitness: 2.5297002814736076
- стартовый сид (initial_program)

## Шаг 1: 3cabd3a8
- поколение: 4; fitness: 6.215842316772742
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: 0f41ba13, 37c83606
- обоснование LLM: I will improve upon the highly successful Volume-Conditioned Trend Agreement (VCTA) framework from Parent 2. By replacing the simple moving average trend signal with a path quality metric (specifically, path stability using the price trend's cross-sectional quality) and adding a short-term reversal anchor to improve entry timing, we can reduce momentum style correlation while enhancing returns, as suggested by [new_mechanism_search] and [reversal_interaction]. All signals will be smoothed with a decay filter to keep turnover low.
  - изменение: Replaced simple price-distance averages with a path quality trend metric and subtracted a short-term reversal anchor to optimize entry timing.
  - изменение: Integrated volume-price correlation with a smoothed turnover-conditioned scaling mechanism.

## Шаг 2: 39bca9c3
- поколение: 5; fitness: 5.579695440679377
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: 3cabd3a8, 6e4bb7cf
- обоснование LLM: This model blends the structural trend and path quality dynamics of Parent 1 with the highly distinctive macro-conditioned RUONIA rate sensitivity of Parent 2. To drastically reduce transaction costs, we increase the linear decay smoothing window and replace the raw multiplying aggregation with a clean additive blend.
  - изменение: Replaced the fragile multiplicative ranking logic of trend and volume-price correlation with a robust additive blend to preserve the validity of negative tail signals.
  - изменение: Replaced the noisy 5-day nominal price reversal anchor with a 20-day path-quality-driven intraday versus overnight gap behavior metric.
  - изменение: Extended the final linear decay smoothing window from 25 days to 45 days.
