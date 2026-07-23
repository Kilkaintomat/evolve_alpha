# Происхождение фактора a853e733 (exp_14)

## Шаг 0: ac53d89a (seed_14_bab)
- поколение: 1; fitness: 7.437077441076373
- стартовый сид (initial_program)

## Шаг 1: a853e733
- поколение: 2; fitness: 7.5139803443317685
- архетип мутации: Approach Synthesis (модель google/gemini-3.5-flash)
- кроссовер, родители: ac53d89a, 2e730bfb
- обоснование LLM: Synthesizes low-beta/volatility mechanics with trend stability via volume-weighted average price (VWAP) pressure. To escape the high style correlation of pure beta (0.75) and pure momentum (0.82), we create a combined metric: low-volatility names that also display steady positive VWAP pressure, and smoothed with a slow decay parameter to aggressively reduce turnover.
  - изменение: Constructed a hybrid volume-weighted price pressure indicator scaled by rolling volatility.
  - изменение: Applied cross-sectional ranking with aggressive temporal smoothing via TS_MEAN and EMA.
