# Factor `74666fa0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`28430cd5`; explore=`1d23ce1c`; inspirations=`4f08f7e3`, `99f1e5af`

## Why this mutation
The current signal suffers from excessive lag and turnover due to the 60d EMA. I am introducing a dual-stream approach: a fast microstructure component for immediate alpha capture and a slower trend-filter component, rebalanced with shorter lookback windows to correct the identified decay-horizon mismatch.

## Insights used
- [strategy_mutation][harmful][high]: High factor_autocorr_raw (0.957) and high turnover (32.7). The EMA(60) induces excessive lag.
- [strategy_mutation][beneficial][high]: Add an interaction term: multiply the gap signal by the sign of the recent 5-day trend (using SLOPE_T).
- [matrix_reinitialization][beneficial][medium]: The vol_scale component uses a 60-day median turnover. Replace this with a 20-day rank of turnover relative to its own history.

## Concrete changes from the parent
1. **Reduced smoothing and parameter lookbacks to improve information decay; specifically reduced EMA window from 60 to 10 days.** — High autocorrelation and low information decay suggest the signals are being over-smoothed. Faster adaptation is needed to capture the alpha identified in short-term microstructure.
2. **Introduced a trend-aware interaction gate for the overnight gap signal using a 5-day directional slope.** — Multiplying the gap signal by the trend sign ensures the signal aligns with the prevailing momentum, reducing the incidence of 'catching falling knives' and improving the robustness of the overnight drift signal.
3. **Replaced static median liquidity scaling with a rolling 20-day rank of turnover.** — MOEX liquidity is notoriously lumpy. Using a relative rank normalization over a shorter window makes the signal more adaptive to recent market participation levels rather than long-term averages.

