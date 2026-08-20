# Factor `03d5fcab` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f03ae666`; explore=`8899a0df`; inspirations=`ee1e5806`, `a5dfa922`

## Why this mutation
The current signal suffers from excessive turnover and brittle volatility scaling. By introducing a Parkinson-based vol-scaler and replacing the hard trend mask with an EMA-smoothed regime filter, we enhance stability and path-quality, while reducing turnover via longer decay windows.

## Insights used
- turnover_reduction
- strategy_mutation
- volatility_scaling

## Concrete changes from the parent
1. **Replaced hard trend-based regime masks with a continuous, EMA-smoothed regime filter to prevent signal discontinuities.** — Binary masks often lead to sharp turnover at regime boundaries. An EMA-smoothed continuous signal allows for a gradual transition of conviction, improving turnover and reducing tail-risk during market pivot points.
2. **Switched return standard deviation scaling to a Parkinson-range vol-scaler.** — Standard return-based volatility can be pro-cyclical and noisy. Parkinson range provides a more robust estimate of intraday idiosyncratic risk, leading to more stable position sizing that is less prone to sudden spikes in market stress.
3. **Increased decay windows for component synthesis to push factor_autocorr_raw above 0.9.** — High turnover (34.7) is a primary fitness drag. Lengthening the decay windows prioritizes signal persistence over raw responsiveness, which better aligns with the long-only book's transaction costs.

