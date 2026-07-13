# Происхождение фактора ce46092f (exp_12)

## Шаг 0: c3c79a40 (seed_29_obv_slope)
- поколение: 1; fitness: 4.350225197510511
- стартовый сид (initial_program)

## Шаг 1: ce46092f
- поколение: 4; fitness: 4.44565190069254
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: c3c79a40, c28d2944
- обоснование LLM: We preserve the successful volume-conditioned overnight gap mechanism of Parent 2, which enjoys extremely low style correlation (0.184). To address its high turnover penalty (144.8%), we apply DECAYLINEAR smoothing to the trend components and condition them on a smoother, 60-day volume rank, while using Parkinson-style high-low range volatility to scale our directional trend signals.
  - изменение: Smooth the final combined multi-horizon signals using a running time-series mean or linear decay to drastically reduce trading turnover.
  - изменение: Condition trend indicators with Parkinson-style high-low range volatility ratio in place of simple daily signs to capture low-volatility risk premium regimes.
