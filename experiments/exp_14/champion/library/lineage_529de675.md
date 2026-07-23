# Происхождение фактора 529de675 (exp_14)

## Шаг 0: f0b7e1cd (seed_29_obv_slope)
- поколение: 1; fitness: 5.671676298229845
- стартовый сид (initial_program)

## Шаг 1: 529de675
- поколение: 4; fitness: 5.54895521237528
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: f0b7e1cd, 370b7d62
- обоснование LLM: We preserve the highly successful long-term DECAYLINEAR smoothing (which controls the turnover penalty) and the multi-factor structure of Parent 2, but we address the high style correlation (0.806) and the division-by-zero fragility. By replacing simple close-to-open gaps with robust LOG ratios of price-to-VWAP and scaling with volume-turnover dynamics, we target a low style correlation (below 0.33) while preserving the low-turnover trading characteristics.
  - изменение: Replaced fragile division-based gap pricing with a scale-invariant LOG ratio of price vs VWAP and overnight gap to eliminate penny-stock vulnerability.
  - изменение: Substituted the high-beta style-mimicking component with a liquidity-turnover pressure signal, combining the log close-to-vwap spread with volume turnover ratio.
