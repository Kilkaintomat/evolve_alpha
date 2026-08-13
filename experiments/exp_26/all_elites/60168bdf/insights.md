# Factor `60168bdf` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`51fed563`; explore=`37f416dd`; inspirations=`cc92a648`, `08f51179`

## Why this mutation
The parent factor suffered from high churn and weak information content due to short-term correlation noise. I replaced the transient high/volume correlation mechanism with a structural liquidity-based anomaly using the Corwin-Schultz spread proxy (high/low price ratio) and normalized turnover, significantly increasing the robustness and reducing the churn relative to the original implementation.

## Insights used
- [mechanism_change][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced transient high-volume correlation with a structural Amihud-style liquidity/volatility interaction.** — Shifting from 3-day short-term correlation to multi-bar liquidity and volatility metrics reduces sensitivity to microstructure noise and captures more persistent risk premia.
2. **Integrated an Amihud-like turnover normalization and Parkinson volatility scaling.** — Normalizing turnover against a 60-bar moving average isolates structural liquidity shocks while the Parkinson volatility scale normalizes for regime-dependent signal noise.

