# Factor `c6b6217f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bb5947ca`; explore=`4d17db06`; inspirations=`49183919`, `d494d245`

## Why this mutation
Increased signal persistence by extending the DECAYLINEAR window and introduced exogenous macro-data (USDRUB) to differentiate the strategy from pure momentum clones. These changes address high signal turnover and style correlation issues while incorporating regime-sensitive information.

## Insights used
- [strategy_mutation][beneficial][high]
- [style_diversification][harmful][high]
- [mechanism_expansion][beneficial][medium]

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 8 to 30 bars, and integrated a 30-bar rolling rank of USDRUB changes.** — Extending the smoothing window reduces high-frequency noise and lowers excessive signal turnover (observed at 75.8 in parent). Incorporating USDRUB provides non-momentum alpha, helping to reduce the high style correlation with trend-following factors.
2. **Replaced the volatile equal-weight composite with a Rank-based normalization capped by volume conviction.** — Normalizing components via Rank ensures each factor contributes uniformly, while volume conviction (rel_vol) acts as a structural gate against noise-driven trade execution, improving robust cross-sectional performance.

