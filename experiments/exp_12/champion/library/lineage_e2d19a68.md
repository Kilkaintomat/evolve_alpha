# Происхождение фактора e2d19a68 (exp_12)

## Шаг 0: 4d617d35 (seed_52_trend_multi_ma)
- поколение: 1; fitness: 2.024974637280583
- стартовый сид (initial_program)

## Шаг 1: 5791dbb6
- поколение: 2; fitness: 2.754182835460417
- архетип мутации: Approach Synthesis (модель google/gemini-3.5-flash)
- кроссовер, родители: 4d617d35, d2c2a2c8
- обоснование LLM: This model blends the multi-horizon trend framework of Parent 1 with the liquidity/volatility interaction inspired by Parent 2. By conditioning price-to-VWAP trends directly on volume-weighted turnover dynamics and using slow horizons, we address both high turnover and style-clone correlation simultaneously.
  - изменение: Transitioned trend assessment from closing price to VWAP and applied slower rolling windows. Removed horizons under 40.
  - изменение: Conditioned the trend deviation by volume surges relative to its historic moving average.

## Шаг 2: e2d19a68
- поколение: 3; fitness: 5.237354516943295
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: 5791dbb6, e9b1c0f0
- обоснование LLM: We combine the high-performance multi-horizon VWAP framework of Parent 1 with the low style correlation microstructure concepts of Parent 2. By robustly ranking the volume surge multiplier and adding an overnight gap-accumulation regime filter, we dramatically improve the signal's stability, combat turnover, and preserve independent predictive power.
  - изменение: Smooth and rank-scale the volume surge indicator to prevent outlier distortion and reduce high-frequency turnover noise; specifically replaced raw `vol_surge` with a 10-day `EMA` of its cross-sectional `RANK`.
  - изменение: Incorporate overnight gap sentiment to condition the trend deviation signals; specifically computed the sign of the overnight gap (open relative to previous close) and smoothed it over a multi-week horizon.
