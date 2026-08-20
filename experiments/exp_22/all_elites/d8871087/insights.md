# Factor `d8871087` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ce84ef55`; explore=`b4a4e35f`; inspirations=`b3ad48b7`, `6d024b73`

## Why this mutation
The mutation replaces the high-turnover mechanism with a more stable, decay-linear weighted signal and incorporates the recommended liquidity-aware microstructure indicators. By shifting to a 120-day window and applying decay-linear weights, we reduce signal churn and enhance the decay horizon, directly addressing the turnover and regime-consistency issues identified in the lineage.

## Insights used
- The current mechanism is a slow-moving directional count (60-day) with a high rank autocorrelation (0.98). Mutation should introduce faster signals like 5-day volume-price correlation to lower turnover regularizer impact.
- Factor uses only close prices. Evidence (rank_ic=0.023) suggests marginal predictive power; adding VWAP-to-close ratio or abnormal volume shocks would introduce distinct information not captured by simple directional counts.
- The 60-day window is rigid; the factor information decays within 40 days. Reducing window lengths for the directional count or using DECAYLINEAR would better align with the decay horizon.

## Concrete changes from the parent
1. **Integration of decay-linear weighting into directional price signals and multi-source liquidity metrics.** — Decay-linear weighting emphasizes recent observations, effectively mitigating the 'stale signal' problem inherent in long-window directional counts while maintaining structural persistence.
2. **Transitioning from raw close-price directional counts to a liquidity-aware microstructure signal (VWAP-to-Close ratio).** — The VWAP-to-Close ratio captures intraday pressure and liquidity-driven price movement, providing an independent alpha source that is less correlated with naive momentum.

