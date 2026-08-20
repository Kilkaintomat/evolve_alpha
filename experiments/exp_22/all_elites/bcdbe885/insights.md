# Factor `bcdbe885` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a3b654bd`; explore=`12ee5c23`; inspirations=`c1e1f625`, `55e4bfdf`

## Why this mutation
This model combines robust price-momentum with microstructure-based liquidity regulation to address high turnover and style-cloning issues. By replacing the simple 20rd momentum with a volatility-normalized relative strength component and introducing an Amihud-like liquidity penalty, we enhance signal stability and beta-neutral consistency.

## Insights used
- [mechanism_expansion][beneficial][high]
- [policy_bias_optimization][fragile][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced simple return-based momentum with a normalized price-position signal using the Parkinson range for volatility scaling.** — Normalizing by the high-low range (Parkinson) dampens the impact of noise-heavy high-volatility names on the cross-sectional ranking, leading to more stable rank-IC and better style alignment.
2. **Integrated a liquidity-adjusted turnover filter using the daily volume-to-shares-traded ratio.** — By penalizing stocks with extreme turnover ratio (liquidity-strained), we avoid the high-churn, low-capacity regimes that previously penalized the fitness via turnover regularization.

