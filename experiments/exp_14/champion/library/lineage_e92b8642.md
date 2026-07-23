# Происхождение фактора e92b8642 (exp_14)

## Шаг 0: e89d55c4 (seed_59_attention_slow)
- поколение: 1; fitness: 4.534518869649798
- стартовый сид (initial_program)

## Шаг 1: e92b8642
- поколение: 3; fitness: 5.786537868123185
- архетип мутации: Approach Synthesis (модель google/gemini-3.5-flash)
- кроссовер, родители: e89d55c4, f5173533
- обоснование LLM: This model synthesizes Parent 1's volume-attention logic with Parent 2's low-turnover, volatility-scaled-trend architecture. By shifting from raw volume to shares turnover (solving the volume scaling issue) and interacting this liquidity-attention shock with the price-trend sign, we achieve a trend-conditioned liquidity premium while keeping turnover low via Parent 2's slow temporal filters.
  - изменение: Substituted raw volume with normalized share turnover ratio to ensure cross-sectional comparability of attention surges.
  - изменение: Interacted the smoothed liquidity shock with the sign of the medium-term price trend.
  - изменение: Maintained a slow 30-day EMA smoothing filter on the final rank to protect against high turnover penalties.
