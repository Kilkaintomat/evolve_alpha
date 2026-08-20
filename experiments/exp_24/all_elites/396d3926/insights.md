# Factor `396d3926` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fd62151c`; explore=`18e3bb16`; inspirations=`926bd9cd`, `75355bf9`

## Why this mutation
The model reduces style cloning by replacing standard reversal/VWAP signals with an abnormal volume-based liquidity anomaly and a macro-sensitive USDRUB correlation tilt. By shortening Parkinson volatility scaling to 10 days and introducing stronger rank-based normalization, the factor gains agility while keeping turnover manageable through implicit smoothing.

## Insights used
- strategy_mutation
- feature_engineering
- turnover_optimization

## Concrete changes from the parent
1. **Replaced generic mean-reversion with an abnormal volume-based liquidity reversal mechanism.** — Standard 20-day reversal is prone to style cloning. Abnormal volume provides a structural proxy for liquidity-driven price distortion, which often reverses independently of momentum.
2. **Incorporated a macro-conditioned tilt using rolling correlation with USDRUB returns.** — Adding USDRUB sensitivity diversifies the factor's source of alpha away from pure equity momentum, addressing the high style_max_corr detected in the lineage.
3. **Reduced Parkinson volatility window from 20 to 10 days and implemented rank-based normalization.** — Shortening the window improves reaction speed to volatility spikes, while using rank-based normalization instead of raw EMA avoids outlier dominance, improving signal stability.

