# Factor `a88b33be` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`4d0098c4`; explore=`6fd08d88`; inspirations=`f2d19a4d`, `898cdadf`

## Why this mutation
I am combining proven momentum-residualization techniques with a new microstructure-driven volatility scaling mechanism. By extending the momentum decay window and introducing a volatility-weighted microstructure filter, I aim to address high turnover while improving signal persistence during regime shifts.

## Insights used
- strategy_mutation[beneficial][high]
- parameter_tuning[rigid][medium]
- policy_bias_optimization[fragile][high]

## Concrete changes from the parent
1. **Increased the residual momentum decay window from 120 days to 210 days to better capture longer-term trends and reduce high churn.** — High signal turnover and a short decay horizon suggest that the momentum signal is currently over-sensitive to noise. Lengthening the decay window stabilizes the signal, which should reduce annual signal turnover and improve the turnover-adjusted fitness.
2. **Integrated an intraday 'gap' signal (Open/Close shift) into the microstructure component, providing an overnight information proxy.** — Augmenting price-volume divergence with overnight gap information allows the factor to capture information diffusion across market sessions, which is typically more persistent and less prone to intraday noise than simple VWAP divergence.
3. **Introduced volatility scaling on the composite alpha by applying a 60-day rolling TS_STD of idiosyncratic returns.** — The negative Martin recency score indicates poor performance consistency during specific market episodes. Scaling the signal by its rolling idiosyncratic volatility dampens exposure during high-uncertainty regimes, improving performance stability.

