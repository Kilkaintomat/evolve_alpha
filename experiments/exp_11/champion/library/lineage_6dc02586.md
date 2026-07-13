# Происхождение фактора 6dc02586 (exp_11)

## Шаг 0: ab765cab (seed_6_high_52w)
- поколение: 1; fitness: 2.9993049973874806
- стартовый сид (initial_program)

## Шаг 1: 6dc02586
- поколение: 2; fitness: 2.6490322887315734
- архетип мутации: Approach Synthesis (модель google/gemini-3.5-flash)
- кроссовер, родители: ab765cab, 2fe60304
- обоснование LLM: We combine the anchoring mechanism of the 52-week high (Parent 1) with the volume flow insights from OBV and resistance-breakout dynamics (Parent 2). To satisfy the critical guidelines, we drastically reduce signal turnover and market exposure by applying smoothing and beta-residualization.
  - изменение: Formulate a volatility-adjusted proximity to the rolling maximum price (52-week high) using volume-weighted average price (vwap) to highlight true support levels; specifically dividing the distance to high by rolling standard deviation of returns.
  - изменение: Beta-residualize the returns or prices used in the momentum/anchoring calculation to remove market-wide regime biases.
  - изменение: Apply a linear decay or exponential moving average (EMA) smoothing to the raw proximity signal before the cross-sectional ranking to lower daily portfolio rebalancing turnover.
