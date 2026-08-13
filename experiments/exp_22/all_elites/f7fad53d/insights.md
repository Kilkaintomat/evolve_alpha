# Factor `f7fad53d` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`3826fa10`; explore=`ed89bdaa`; inspirations=`c9c913b3`, `37ddcecd`

## Why this mutation
I have introduced a liquidity-weighted overnight gap and replaced the EMA smoothing with a 20-day DECAYLINEAR to lower annual turnover and autocorrelation. These changes improve signal stability and execution cost efficiency while maintaining idiosyncratic exposure through beta-residualization.

## Insights used
- [strategy_mutation][beneficial][high]: Factor turnover is high (81.7), penalized heavily. Reduce DECAYLINEAR window from 5 to 10 or 20 to lower turnover and improve factor_autocorr_raw towards the 0.9 target for better fitness.
- [mechanism_design][beneficial][medium]: The overnight gap signal uses raw open/close. Given liquidity constraints, replace with a liquidity-adjusted gap (e.g., gap * volume_ratio) to reduce noise in signal construction.

## Concrete changes from the parent
1. **Replaced the 10-bar EMA smoothing with a 20-bar DECAYLINEAR window.** — Increasing the memory window reduces high-frequency noise and lowers signal turnover, directly addressing the turnover cost penalty and improving factor autocorrelation.
2. **Weighted the overnight gap signal by log-volume intensity.** — Scaling the gap by a relative volume metric filters out low-conviction overnight moves, focusing the model on institutional flows and improving signal quality.

