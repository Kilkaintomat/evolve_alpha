# Происхождение фактора 70fc2111 (exp_14)

## Шаг 0: 2e730bfb (seed_22_price_ma)
- поколение: 1; fitness: 6.22922769020793
- стартовый сид (initial_program)

## Шаг 1: 70fc2111
- поколение: 2; fitness: 3.2383283802127516
- архетип мутации: Approach Synthesis (модель google/gemini-3.5-flash)
- кроссовер, родители: 2e730bfb, ac53d89a
- обоснование LLM: We combine the trend-following logic of Parent 1 with volume-weighted metrics and price-volume interactions to escape the momentum clone trap (style_max_corr 0.826). By scaling the price-to-VWAP gap by rolling turnover and smoothing the cross-sectional rank with a slow EMA, we lower the turnover penalty and target a highly persistent behavioral trend premium.
  - изменение: Replaced the raw close versus simple moving average with a volume-weighted average price (VWAP) gap scaled inversely by its rolling volatility to target stable, high-quality trends.
  - изменение: Scaled the trend signal by rolling turnover to reward liquid, high-volume participants and penalize illiquid, dry breakouts.
  - изменение: Applied an EMA smooth filter of 30 bars on the final cross-sectional rank to drastically reduce signal churn.
