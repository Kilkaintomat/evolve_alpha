# Происхождение фактора 98dcd244 (exp_14)

## Шаг 0: 2e730bfb (seed_22_price_ma)
- поколение: 1; fitness: 6.22922769020793
- стартовый сид (initial_program)

## Шаг 1: 370b7d62
- поколение: 3; fitness: 8.459622423394467
- архетип мутации: Guided Innovation (модель google/gemini-3.5-flash)
- кроссовер, родители: 2e730bfb, 85944c56
- обоснование LLM: This mutation preserves the low style-correlation framework of Parent 2 while fixing critical fragility vectors. We replace the fragile high/low range divisor with a trailing volatility filter, substitute the destructive multiplicative interaction with an additive combination, and increase signal smoothing to reduce turnover below the high-drag threshold.
  - изменение: Replace fragile intraday range denominator with trailing close price volatility to prevent zero-division spikes, specifically replacing `(h - lo)` with `TS_STD(c, 21)`.
  - изменение: Convert multiplicative signal interaction to additive combination to prevent sign-cancellation of strong individual alpha components.
  - изменение: Increase the final DECAYLINEAR smoothing window from 42 to 63 days to further reduce high-turnover drag and align with the T+2 execution delay.

## Шаг 2: 98dcd244
- поколение: 4; fitness: 4.853323847577152
- архетип мутации: Approach Synthesis (модель google/gemini-3.5-flash)
- кроссовер, родители: 370b7d62, 07fb4786
- обоснование LLM: This mutation synthesizes Child 1 of Parent 1 (which used a volume-surge weighted VWAP pressure) with Parent 2's trend-signed value surge. By transitioning from simple price momentum trends to a volume-conditioned VWAP/value pressure structure, we can directly attack the high style correlation (0.806 in Parent 1) and shift the factor's style footprint below the 0.33 threshold into a novel liquidity-microstructure niche.
  - изменение: Replaced the raw price overnight gap division with a scale-invariant difference of log prices.
  - изменение: Synthesized a volume-weighted VWAP pressure metric normalized by rolling volatility and crossed with a ruble-denominated surge proxy.
  - изменение: Retained the long-horizon 63-day linear decay (DECAYLINEAR) for the combined portfolio weights.
