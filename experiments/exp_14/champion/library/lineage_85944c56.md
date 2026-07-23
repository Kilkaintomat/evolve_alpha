# Происхождение фактора 85944c56 (exp_14)

## Шаг 0: ac53d89a (seed_14_bab)
- поколение: 1; fitness: 7.437077441076373
- стартовый сид (initial_program)

## Шаг 1: 85944c56
- поколение: 2; fitness: 6.1044579225427515
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: ac53d89a, e3dc9d1d
- обоснование LLM: We combine the structural stability of Parent 1's low-beta concept with Parent 2's price pressure concept, mediated by overnight gap behavior to solve the high niche similarity and high turnover issues. By smoothing the combined signal with a longer-horizon decay, we ensure low annual turnover and robust performance across regimes.
  - изменение: Introduced a slow-decaying low-beta interaction with overnight gap and intraday pressure to capture higher-alpha, style-differentiated behaviors.
  - изменение: Implemented a long-window linear decay smoothing (DECAYLINEAR with 42 bars) on the combined ranking matrix.
