# Factor `8fb06cd6` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`14332e50`; explore=`8fa6ded9`; inspirations=`30496885`, `3e893c46`

## Why this mutation
Combining momentum, microstructure, and macro signals into a smoother framework to balance predictive edge with turnover constraints. We integrate EMA smoothing and volatility scaling to stabilize the ranking, directly addressing high-turnover failure modes identified in lineage.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_optimization][fragile][medium]
- [parameter_tuning][rigid][medium]

## Concrete changes from the parent
1. **Implemented a DECAYLINEAR smoothing mechanism on the final signal to reduce churn and enforce signal persistence.** — High turnover (107.5) was a primary fitness drain; linear decay improves rank autocorrelation and stabilizes the long-only book churn.
2. **Extended volatility scaling windows from 20 to 60 days to match the longer-term structural momentum horizon.** — Short-term volatility estimates are noisy and cause signal instability; 60-day windows provide a more robust regime-adaptive normalization.
3. **Replaced static USDRUB scalars with a cross-sectional beta interaction.** — Static macro-bets are style-constrained; multiplying by asset-level macro beta allows the mechanism to capture idiosyncratic sensitivity to macro trends.

