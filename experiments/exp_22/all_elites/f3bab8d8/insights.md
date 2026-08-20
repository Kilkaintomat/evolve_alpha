# Factor `f3bab8d8` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`5d9d61f4`; explore=`05e81010`; inspirations=`d000a747`, `8e42e1a9`

## Why this mutation
I have replaced the stagnant 60-day price rank with a multi-component micro-structural signal. By combining gap-based return signals and range-based price position, I reduce stylistic correlation while maintaining robust cross-sectional ordering.

## Insights used
- Introduce overnight vs intraday decomposition by comparing (open/close) returns to the rank, targeting gap-based inefficiencies rather than pure trailing price rank.
- Current mechanism is a simple 60-day price rank, causing high style_max_corr (0.925) and near-clone rejection risk.
- Use Corwin-Schultz spread estimates (high/low ratios) as a factor component to capture liquidity-based anomalies, which are distinct from the saturated price-momentum family.

## Concrete changes from the parent
1. **Implemented multi-component signal blending with Corwin-Schultz spread and overnight gap returns.** — Moving away from simple price-level rank reduces style correlation. Combining gap-returns and liquidity spreads captures alpha that standard momentum models miss.
2. **Applied cross-sectional ZSCORE to individual signal components before summation.** — ZSCORE normalization ensures that components with different numerical distributions contribute equally to the final ranking, improving stability.

