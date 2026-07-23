# Происхождение фактора 70d6a35b (exp_14)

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

## Шаг 2: 70d6a35b
- поколение: 4; fitness: 5.068277965915308
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: 85944c56, 370b7d62
- обоснование LLM: The parent factor achieves excellent performance (fitness 8.46) but suffers from high style correlation (0.806), risking clone rejection. I will integrate a volume-price liquidity mechanism (VWAP-close pressure and relative turnover) to break style alignment while retaining the successful slow DECAYLINEAR smoothing structure.
  - изменение: Replaced raw price-gap and beta formulas with VWAP-to-close liquidity divergence, capturing volume-price cross-sectional pressure.
  - изменение: Preserved the ultra-slow 63-day DECAYLINEAR smoothing filter to keep signal turnover extremely low.
