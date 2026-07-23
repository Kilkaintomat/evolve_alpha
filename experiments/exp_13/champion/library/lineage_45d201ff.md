# Происхождение фактора 45d201ff (exp_13)

## Шаг 0: 0b40c536 (seed_50_consistency)
- поколение: 1; fitness: 3.8860517959899856
- стартовый сид (initial_program)

## Шаг 1: 45d201ff
- поколение: 2; fitness: 5.046525286059593
- архетип мутации: Approach Synthesis (модель google/gemini-3.5-flash)
- кроссовер, родители: 0b40c536, 0aa39506
- обоснование LLM: This model synthesizes a novel interaction between sign-based trend consistency (from Parent 1) and raw liquidity/volatility structures derived from high-low price ranges (from Parent 2). By scaling sign-only consistency with Corwin-Schultz-style log high-low range information, we reward stocks that grind up day-after-day on low volatility/spread while heavily discounting or penalizing high-spread/noisy moves. This targeted combination aims to lower both drawdown depth and signal turnover.
  - изменение: Synthesized a quality-adjusted momentum metric by combining sign-based return consistency with a long-term inverse log-range penalty.
  - изменение: Implemented temporal smoothing on the interaction factor using a combination of medium-term (63-bar) and long-term (126-bar) trailing averages.
