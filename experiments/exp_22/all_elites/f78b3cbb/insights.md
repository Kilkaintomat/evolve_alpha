# Factor `f78b3cbb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`02254831`; explore=`292e1332`; inspirations=`6aea9453`, `25ed0dec`

## Why this mutation
I am introducing a robust cross-sectional trend-quality metric using RSQUARE_T to replace the saturated IMAX-based momentum, and I am incorporating a faster-reacting volatility scaling component to improve the signal's responsiveness to microstructure stress. These changes address the reported inconsistency in martin_recency and style correlation while maintaining the turnover efficiency of the parent.

## Insights used
- [strategy_mutation][beneficial][medium]: Replacing IMAX(h, 30) / 30 with trend-quality metric like RSQUARE_T reduces style correlation.
- [threshold_tuning][beneficial][medium]: Introducing a faster-moving component (EMA 5) for Parkinson volatility scaling allows the signal to adapt more rapidly to volatility regime shifts.
- [mechanism_expansion][beneficial][medium]: Add an overnight gap reversal mechanism (e.g., -RANK(gap)) instead of just the gap component to exploit mean-reversion anomalies.

## Concrete changes from the parent
1. **Replaced the IMAX-based long-term trend component with a rolling RSQUARE_T relative to time, providing a more robust measure of trend quality.** — IMAX is prone to look-back bias and style saturation. RSQUARE_T effectively measures the consistency and strength of a price trend, which helps differentiate genuine momentum from noisy price spikes.
2. **Upgraded Parkinson volatility scaling to use a dual-EMA approach (EMA 20 and EMA 5) for adaptive risk-weighting.** — Integrating a faster 5-day EMA allows the signal to discount positions during rapid spikes in microstructure volatility, protecting the book from drawdowns that currently drag the martin_recency ratio.
3. **Integrated a negative RANK(gap) component to introduce mean-reversion characteristics to the overnight gap signal.** — Exploiting the mean-reversion property of opening gaps adds an orthogonal alpha source that balances the momentum tilt, reducing the overall correlation to canonical style factors.

