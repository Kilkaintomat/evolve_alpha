# Factor `744ad4d8` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`b65b2140`; explore=`f013b837`; inspirations=`d0adbe5d`, `472761d5`

## Why this mutation
The previous signal suffered from high turnover and near-zero RankIC due to collinearity and insufficient decay. By decoupling the microstructure VWAP-deviation from the residual return signal and introducing a long-window (60-bar) decay coupled with a rank-normalized volatility filter, I aim to stabilize the ranking and reduce the turnover regularizer penalty.

## Insights used
- turnover_reduction
- strategy_mutation
- parameter_tuning

## Concrete changes from the parent
1. **Decoupled microstructure signal construction from residual return by using distinct, non-overlapping smoothing windows and normalizing the volume-price deviation.** — Previous models used identical 60-bar windows for both components, leading to signal collinearity. By decoupling, we allow each anomaly (microstructure vs. beta-neutral momentum) to evolve at its own information decay rate.
2. **Implemented a rank-normalized volatility filter using a 60-bar Parkinson range.** — The high turnover indicated the model was chasing transient noise in volatile stocks. Normalizing the final alpha by the inverse of the Parkinson volatility (ranked) limits the influence of high-churn, high-volatility names, improving overall signal persistence.

