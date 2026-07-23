# Происхождение фактора b52547db (exp_14)

## Шаг 0: f0b7e1cd (seed_29_obv_slope)
- поколение: 1; fitness: 5.671676298229845
- стартовый сид (initial_program)

## Шаг 1: b52547db
- поколение: 3; fitness: 7.4207222098742625
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: f0b7e1cd, 07fb4786
- обоснование LLM: We combine the robust trend-conditioned volume flow mechanism with cross-sectional normalization to cure extreme volume outliers. We also introduce a longer decay filter to target lower turnover and decouple the style correlation from standard momentum.
  - изменение: Apply cross-sectional RANK normalization to the volume/value surge ratio before interacting with the trend sign, stabilizing outlier-driven spikes.
  - изменение: Increase the decay window to a slower 63-day DECAYLINEAR filter to reduce trading churn and lower canonical style correlation.
