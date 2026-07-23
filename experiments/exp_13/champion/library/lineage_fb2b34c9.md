# Происхождение фактора fb2b34c9 (exp_13)

## Шаг 0: 7ba213fe (seed_29_obv_slope)
- поколение: 1; fitness: 4.350225197510511
- стартовый сид (initial_program)

## Шаг 1: fb2b34c9
- поколение: 2; fitness: 4.80806260239849
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: 7ba213fe, 62585b03
- обоснование LLM: We combine the price-volume insights from Parent 1 with the robust market-residualization framework of Parent 2. By computing On-Balance Volume on market-residualized returns and scaling it, we create a slow, smooth, low-turnover factor that captures institutional flow patterns without being a plain price-momentum clone.
  - изменение: Compute On-Balance Volume (OBV) on market-residualized returns instead of raw prices to strip out market-wide beta trends, and smooth the signal using a long EMA window to minimize turnover.
