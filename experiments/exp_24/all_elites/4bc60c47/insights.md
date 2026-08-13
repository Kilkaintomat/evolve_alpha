# Factor `4bc60c47` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`e601c2ed`; explore=`18df6185`; inspirations=`82651b54`, `bc3d1b37`

## Why this mutation
The current model suffers from excessive turnover due to fast-decaying microstructure signals. By increasing the EMA windows and integrating a volatility-dampened residual return, I aim to lower signal inertia and stabilize the beta-neutral book's performance.

## Insights used
- [turnover_reduction][harmful][high]
- [parameter_tuning][fragile][medium]
- [signal_decomposition][beneficial][high]

## Concrete changes from the parent
1. **Increased the signal smoothing window for idiosyncratic returns from 60 to 126 days.** — Longer smoothing reduces high-frequency noise and turnover, which is critical given the high signal turnover (145.1) and poor rank autocorrelation (0.599) observed in the history.
2. **Extended the beta estimation window from 42 to 126 days.** — A longer estimation window provides a more stable regime-neutral estimate, preventing transient market shocks from causing spikes in the residual return component.

