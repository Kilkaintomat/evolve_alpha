# Factor `79eca52a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`df0306e1`; explore=`60412476`; inspirations=`d000a747`, `9311325b`

## Why this mutation
The current factor suffers from high signal turnover which penalizes fitness. By integrating a smoothed decay-weighted momentum with an overnight gap component and normalizing via ZSCORE-clipped ranks, we preserve the strong microstructure intuition while adding temporal stability and regime-aware scaling.

## Insights used
- [strategy_mutation] (harmful) (high): High signal turnover (260.5) significantly penalizes fitness. The current mechanism is too volatile. Increase the decay window for trend_signal or introduce a smoothing EMA to reduce rank autocorrelation and turnover.
- [strategy_mutation] (beneficial) (medium): The 'overnight_gap' term is a strong indicator of overnight news. Consider augmenting this by checking if the gap direction aligns with the trailing 5-day return to filter out noise.
- [strategy_mutation] (fragile) (medium): The composite signal is vulnerable to extreme value outliers due to the use of RANK inside the final step. Replace RANK with ZSCORE and clip at 3 standard deviations to improve cross-sectional stability.

## Concrete changes from the parent
1. **Replaced pure RANK-based rank-standardization with a ZSCORE implementation clipped at +/-3 standard deviations; applied as the final factor transform.** — Pure ranking can over-amplify noise in the tails and obscures signal magnitude; ZSCORE clipping provides a more stable, differentiable cross-sectional signal that reduces outlier influence while maintaining tail informativeness.
2. **Extended decay window for trend signal to 60 days and added an overnight gap component filtered by trailing 5-day trend directionality.** — Expanding the momentum lookback reduces turnover by dampening reaction to micro-noises; filtering the overnight gap by the short-term trend direction ensures that overnight information is aligned with prevailing price momentum, improving signal persistence.

