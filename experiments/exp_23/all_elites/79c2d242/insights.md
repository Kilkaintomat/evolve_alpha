# Factor `79c2d242` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0b0f0fe0`; explore=`d147b395`; inspirations=`30496885`, `14332e50`

## Why this mutation
I am replacing the unstable multiplicative signal interaction with a robust additive, normalized framework and introducing a volatility-scaling term to improve consistency. By incorporating specific liquidity metrics (Amihud) and explicit beta-residualization, I address the identified market-beta bias and high turnover issues simultaneously.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_reduction][fragile][high]
- [performance_gap][harmful][high]
- [path_quality][beneficial][medium]

## Concrete changes from the parent
1. **Transitioned from multiplicative signal combination to additive, Z-scored components.** — Multiplicative interactions (A * B * C) amplify noise and create extreme outliers in the ranking; additive combination allows for controlled contribution from idiosyncratic signals and better stability.
2. **Integrated explicit beta-neutralization using 252-day REGBETA.** — Explicitly removing market beta exposure aligns the factor with stock-specific alpha, addressing the performance gap observed in the B2 book.
3. **Introduced a volatility-scaling term (inverse of trailing 20-day standard deviation) and an Amihud-based liquidity factor.** — Scaling by volatility improves consistency during turbulent regimes, while the liquidity factor ensures we only over-weight more reliable, high-liquidity names.

