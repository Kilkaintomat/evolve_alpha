# Происхождение фактора 9945a703 (exp_14)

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

## Шаг 2: 9945a703
- поколение: 4; fitness: 5.7656055829170985
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: 85944c56, fdf8831b
- обоснование LLM: This mutation preserves the strong, orthogonal multi-factor structure of Parent 1 (low beta and intraday pricing pressure) while addressing critical vulnerabilities identified in the program insights. Specifically, we stabilize the high-low denominator using rolling price volatility, condition the intraday pressure with stock turnover surges (from Parent 2's insights), and optimize the decay window to balance signal freshness and execution speed.
  - изменение: Stabilize intraday price pressure using rolling historical price volatility instead of raw high-low ranges to avoid dividing by near-zero numbers during low-volatility regimes.
  - изменение: Condition the intraday buying pressure with stock turnover surge to weight high-conviction moves and filter out low-volume noise.
  - изменение: Increase the decay linear smoothing window from 42 to 60 to optimize the trade-off between alpha decay and execution transaction costs.
