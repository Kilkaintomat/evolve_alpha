# Factor `a42d8878` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`a418a543`; explore=`691f2b36`; inspirations=`e1fdc0ed`, `db30e52a`

## Why this mutation
I introduced a regime-aware volatility normalization and a volume-weighted flow component to differentiate the signal from pure momentum, addressing the high style correlation and excessive turnover. By modulating the momentum decay with a volatility-shock filter, I expect to improve signal consistency (martin_recency) while reducing the regularizer penalty.

## Insights used
- strategy_mutation [harmful] [high]
- style_diversification [harmful] [high]
- mechanism_design [beneficial] [medium]

## Concrete changes from the parent
1. **Replaced static momentum decay with dynamic regime-conditioned smoothing using high-frequency volatility shocks.** — Static decay windows often fail during vol spikes; coupling the momentum decay to a 10-bar Parkinson standard deviation (vol_shock) allows the factor to adapt its persistence dynamically, reducing churn during regime shifts.
2. **Integrated an abnormal volume ratio component into the microstructure signal.** — Replacing simple price ratios with turnover-weighted volume imbalances captures institutional conviction more effectively, which helps lower the style_max_corr with canonical momentum benchmarks.

