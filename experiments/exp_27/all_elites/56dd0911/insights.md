# Factor `56dd0911` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e90ddb9b`; explore=`712f274a`; inspirations=`def4d358`, `1749b4cc`

## Why this mutation
I am introducing a multi-day momentum signal derived from the residualized return series to replace the noisy microstructure daily reversal. By integrating a 252-day beta estimation with a regime-aware interaction of price pressure, I expect to improve the information horizon and reduce the excessive turnover observed in the current microstructure-only approach.

## Insights used
- strategy_mutation [harmful] [high]: The signal has an ic_decay_horizon_raw of 1.0, indicating it is pure short-term noise that loses predictive power immediately. Mutate to use longer-span structural indicators instead of daily microstructure.
- turnover_optimization [fragile] [high]: Signal turnover is 103.7, causing a high penalty. The rank autocorrelation is 0.849. Use DECAYLINEAR or EMA smoothing on the final ranking to increase stability and reduce turnover costs.
- threshold_tuning [rigid] [medium]: The residualization in the final line uses a 60-bar window for REGBETA. This is too short and creates noise. Increase the beta estimation window to 252 bars for a more stable market-neutral projection.

## Concrete changes from the parent
1. **Replace noisy microstructure-only signals with a multi-factor structural momentum composite. Specifically, combined idiosyncratic residual returns with a smoothed price-pressure indicator.** — Microstructure features like daily VWAP divergence are highly transient (ic_decay_horizon=1). Aggregating them with longer-term momentum indicators based on residual returns helps capture persistent trends while diluting short-term noise.
2. **Increase beta estimation window from 60 to 252 bars and apply DECAYLINEAR smoothing to the final combined signal.** — A 60-bar window is too short for stable beta estimation, leading to erratic market-neutral residuals. A 252-bar window provides a more robust, long-term market-neutral context, while DECAYLINEAR smoothing acts as a low-pass filter to reduce turnover.

