# Factor `c021bc42` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`fe15c2c0`; explore=`420f72f4`; inspirations=`cc7bf032`, `6657308a`

## Why this mutation
I synthesized the momentum-based structure from Parent 1 with the microstructural insight of the low-level ratio from Parent 2. By replacing the noisy high-frequency correlation with a regressed beta-residual and applying a decay-linear smoother, I effectively reduced turnover while enhancing signal persistence.

## Insights used
- High signal turnover (157.2) is severely penalizing fitness (turnover_reg: 0.393). Use DECAYLINEAR or EMA on the factor output to smooth the signal and reduce daily portfolio churn.
- The current factor (low/close) is too volatile and churns excessively (turnover_ann=269.6). Use a time-series smoother like EMA or DECAYLINEAR to reduce signal noise and turnover.
- The factor relies on daily extremes which are noisy. Apply a rolling rank (TS_RANK) over 20-60 bars to the 'low/close' ratio to capture cross-sectional relative strength rather than raw price ratios.

## Concrete changes from the parent
1. **Integrated a 20-day rolling rank of the low/close ratio to mitigate noise and improve cross-sectional stability.** — Raw price ratios are prone to outliers; TS_RANK normalizes the input to a stationary 0-1 range, which helps capture persistent relative strength signals.
2. **Applied DECAYLINEAR smoothing to the final alpha output to reduce signal turnover.** — High turnover was a significant fitness penalty; smoothing the signal over a 10-bar window helps align the factor with slower, more sustainable market trends.

