# Factor `4aeba9c9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`05980d5a`; explore=`16cc6f46`; inspirations=`e466e03f`, `1d125e63`

## Why this mutation
This mutation targets the high signal turnover and style correlation observed in the parent by implementing a multi-window flow component and a more robust, non-linear normalization. I am replacing the aggressive 12-bar DECAYLINEAR with a more stable 60-bar EMA to improve signal persistence and reduce the turnover penalty, while introducing a 60-day flow component to capture institutional trends.

## Insights used
- turnover_reduction
- mechanism_expansion
- distribution_tuning

## Concrete changes from the parent
1. **Introduce a composite institutional flow proxy by combining short-term (15-day) and medium-term (60-day) residual return-volume correlations.** — Combining multi-window correlations captures both microstructure noise and institutional trends, reducing reliance on single-window signals and lowering style correlation.
2. **Replace aggressive DECAYLINEAR(12) with a more stable 60-bar EMA and apply SIGNEDPOWER before final ranking.** — Extending the smoothing window drastically reduces annual turnover, directly addressing the turnover regularizer penalty. Applying SIGNEDPOWER before ranking preserves tail information that standard RANK loses, improving the alpha's informative capacity.

