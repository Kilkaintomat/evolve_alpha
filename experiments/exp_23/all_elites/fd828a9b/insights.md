# Factor `fd828a9b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`19f9d0d6`; explore=`4022a3e0`; inspirations=`6303431d`, `995c005f`

## Why this mutation
The current signal suffers from high turnover and noise, limiting its RankICIR. By incorporating volume-price divergence (TS_CORR) and replacing linear residualization with volatility-scaled normalization, the mechanism better captures liquidity frictions while dampening noise.

## Insights used
- High signal turnover (206.5) degrades fitness.
- The close/vwap signal is a microstructure proxy. Improve by combining with turnover-weighted volume imbalances
- MARTIN_RECENCY (-2.942) suggests poor performance consistency. Introduce a volatility-scaling term

## Concrete changes from the parent
1. **Integrated volume-price correlation as a microstructure pressure proxy.** — Adding TS_CORR(ret, volume, 20) helps identify genuine institutional flow rather than simple noise, improving the RankIC and stability of the signal.
2. **Introduced volatility scaling to normalize signal intensity.** — Scaling by rolling standard deviation of returns dampens signal exposure during high-volatility regimes, improving consistency measured by the Martin ratio.
3. **Increased decay window for the microstructure signal.** — Extending the decay filter to 90 days reduces excessive churn, targeting lower turnover and higher RankICIR.

