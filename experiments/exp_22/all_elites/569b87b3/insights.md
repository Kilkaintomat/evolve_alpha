# Factor `569b87b3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f96c32e8`; explore=`ba949d19`; inspirations=`4d17db06`, `9f790892`

## Why this mutation
I am introducing a regime-aware sentiment-reversal framework that utilizes a multiplicative interaction between overnight gap and intraday volume to isolate high-conviction overnight price movements, while dampening noise via a volatility-adjusted rank mechanism. This approach addresses the high turnover and low consistency identified in the lineage by replacing simple additive components with a structured, interaction-based signal and tightening the smoothing parameters to improve recent RankIC consistency.

## Insights used
- strategy_mutation: Introduce an overnight-intraday spread component (Open-Close vs Close-Open) to replace the simple gap factor, leveraging the documented MOEX pattern of overnight gap reversion.
- turnover_optimization: High factor_autocorr_raw (0.944) and high signal_turnover_ann (66.0) cause a heavy turnover penalty (0.165). Reduce DECAYLINEAR window or increase smoothing coefficient to lower trading costs.
- policy_bias: Martin_recency is negative (-5.554), indicating poor consistency across market regimes. Future mutations should incorporate macro-conditioning (e.g., USDRUB or RUONIA slope) to neutralize regime-dependent noise.

## Concrete changes from the parent
1. **Implemented a multiplicative interaction between the overnight gap and relative volume for sentiment, replacing simple additive rank components.** — Multiplicative interactions better isolate high-conviction overnight movements, filtering out low-volume noise that previously caused high turnover and cross-sectional instability.
2. **Incorporated a macro-regime dampener using the USDRUB trend (10-bar slope) to adjust signal sensitivity.** — Macro-conditioning helps neutralize regime-dependent noise, addressing the poor consistency (negative Martin_recency) observed in previous iterations.
3. **Reduced the DECAYLINEAR smoothing window from 15 to 10 bars and added a volatility-rank interaction to prioritize liquid, stable stocks.** — Shortening the decay improves responsiveness while volatility-based rank interactions help lower the overall churn, directly addressing the turnover penalty.

