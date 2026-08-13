# Factor `d4d841ee` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5d9d61f4`; explore=`8e42e1a9`; inspirations=`d000a747`, `02254831`

## Why this mutation
I am introducing a macro-conditioned signal that blends trend momentum with overnight gap behavior to address the poor Martin ratio and high turnover of previous iterations. By incorporating USDRUB trend as a regime filter and using an EMA-smoothed multi-scale momentum, this mechanism aims to improve consistency across different market phases while reducing signal noise.

## Insights used
- strategy_mutation
- policy_bias_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Introduce a macro-conditioned signal component using USDRUB trends as a regime filter.** — Conditioning momentum on macro variables like USDRUB helps the factor adapt to systemic risk regimes, potentially improving performance consistency (Martin ratio) across different time blocks.
2. **Replace single-scale momentum with a multi-scale EMA-smoothed blend.** — Blending shorter and longer momentum windows (e.g., 20 and 60 days) increases the information decay horizon and improves the robustness of the trend identification, reducing turnover-driven noise.

