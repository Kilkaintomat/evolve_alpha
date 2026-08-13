# Factor `1e977b4a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`edb9f7ce`; explore=`ada03afd`; inspirations=`0a3de27e`, `75aa5809`

## Why this mutation
This model transitions from simple price-based momentum to a liquidity-aware microstructure signal. By combining volume-weighted price ranges with a volatility-adjusted momentum decay, the mechanism targets both information diffusion frictions and regime-dependent trend persistence, directly addressing the identified decay and turnover bottlenecks.

## Insights used
- mechanism_design
- turnover_reduction
- feature_engineering

## Concrete changes from the parent
1. **Introduced a volume-weighted return decay mechanism to replace high-churn price signals.** — Using volume-weighted price deviations helps isolate significant institutional-driven moves from noisy intraday price fluctuations, reducing turnover and improving signal signal-to-noise ratio.
2. **Applied an adaptive decay linear smoothing to the rank-normalized signal.** — Smoothing the signal with a decay linear operator ensures higher rank autocorrelation stability, mitigating the excessive turnover penalties seen in the parent factor.

