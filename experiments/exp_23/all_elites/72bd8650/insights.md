# Factor `72bd8650` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f39c5d53`; explore=`b0f0d55b`; inspirations=`15b90b7b`, `7dd1a8e7`

## Why this mutation
The mutation introduces an adaptive intraday-overnight reversal mechanism to address sluggish signal performance and incorporates a dynamic macro-regime modulator to protect against regime-specific drawdowns. By replacing static coefficients with adaptive cross-sectional normalization, we address the harmful martin_recency issues while maintaining the beneficial turnover reduction achieved in the parent.

## Insights used
- [strategy_mutation][beneficial][high]
- [martin_recency][harmful][high]
- [threshold_tuning][fragile][medium]

## Concrete changes from the parent
1. **Integrated an intraday-overnight reversal signal normalized via ZSCORE.** — Exploits short-term liquidity provider mean reversion which is a distinct mechanism from momentum; ZSCORE normalization ensures the cross-sectional impact is bounded.
2. **Replaced static regime coefficients with adaptive cross-sectional scaling.** — Increases robustness to market phases by preventing fixed-coefficient gate suppression during high-volatility regimes.
3. **Increased signal reactivity by blending EMA and DECAYLINEAR smoothing.** — Addresses the sluggish signal turnover identified in the parent by balancing long-term decay with short-term EMA responsiveness.

