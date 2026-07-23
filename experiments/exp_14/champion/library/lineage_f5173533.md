# Происхождение фактора f5173533 (exp_14)

## Шаг 0: 2e730bfb (seed_22_price_ma)
- поколение: 1; fitness: 6.22922769020793
- стартовый сид (initial_program)

## Шаг 1: f5173533
- поколение: 2; fitness: 9.284413923786959
- архетип мутации: Approach Synthesis (модель google/gemini-3.5-flash)
- кроссовер, родители: 2e730bfb, 6683754a
- обоснование LLM: We combine the robust trend-breakout logic from Parent 1 with the illiquidity/volatility mechanics from Parent 2. To avoid the high style correlation of trend following (0.826) and significantly lower the signal turnover, we scale the price-to-MA gap by the asset's trailing volatility (Parkinson-like range proxy derived from high/low) and smooth the resulting signal with a long EMA. High-volatility breakouts are penalized for high churn, while stable, low-volatility trend continuation is promoted.
  - изменение: Extended trend lookback window from 50 to 90 bars and scaled the gap by dynamic range-based volatility.
  - изменение: Applied exponential moving average (EMA) smoothing to the final pre-ranked score matrix.
