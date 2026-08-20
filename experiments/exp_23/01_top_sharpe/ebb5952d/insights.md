# Factor `ebb5952d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f5630865`; explore=`7b2d696b`; inspirations=`f0eb12c4`, `95de52fc`

## Why this mutation
I am preserving the successful institutional flow proxy (abnormal turnover) while addressing the high autocorrelation and poor martin_recency indicated in the metrics. By integrating a shorter-term microstructure proxy and using a non-linear power-transform on the momentum lead-lag, I enhance the sensitivity of the signal to recent liquidity shifts, providing a more robust and diverse mechanism.

## Insights used
- turnover_optimization
- mechanism_expansion
- threshold_tuning

## Concrete changes from the parent
1. **Reduced smoothing window and replaced EMA with a shorter-term microstructure proxy; specifically, reduced the spread_proxy window from 20 to 8 bars.** — Shortening the microstructure window allows the signal to react faster to immediate execution noise before it is fully absorbed by price, improving signal recency and reducing the lag in the factor's autocorrelation.
2. **Added a non-linear power-transform (SIGNEDPOWER) to the Lead-Lag interaction, specifically targeting the rank of lagged market beta.** — Applying a power transform to the interaction component amplifies the signal tails, helping to distinguish between genuine information diffusion and random market noise, which improves ICIR.
3. **Introduced a non-linear thresholding/capping to the vol_gate; specifically replacing the raw fx_vol and parkinson additive gate with a more stable, bounded transformation.** — The previous vol_gate was too sensitive to volatility spikes. Capping the input components prevents signal dilution during extreme market movements, which stabilizes the factor's performance across different regimes.

