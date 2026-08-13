# Factor `77109d61` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`716cb3e1`; explore=`fff1818e`; inspirations=`79743b89`, `003bceab`

## Why this mutation
Used Parent 2's structure as a foundation but addressed the high turnover and low Martin recency by integrating a 252-day trend conviction filter and a macro-regime gate. This hybridizes the proven trend-momentum mechanism with better regime dampening to improve consistency and cost efficiency.

## Insights used
- [turnover_regularization][harmful][high]
- [mechanism_expansion][beneficial][high]
- [martin_recency_improvement][fragile][high]

## Concrete changes from the parent
1. **Increased trend window to 252 days and added an EMA-based long-term vol filter to reduce noise.** — Extending the window mitigates the high signal turnover identified in lineage, while the EMA-based volume conviction filter enforces higher quality institutional entry, stabilizing the factor against short-term noise.
2. **Integrated a macro-regime gate using USDRUB volatility.** — Introducing macro-conditioning filters out low-conviction signals during periods of high FX volatility, which stabilizes the factor during regime shifts and improves overall Martin recency.

