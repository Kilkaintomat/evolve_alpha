# Factor `c3dd2a89` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`eb40344a`; explore=`fb3bc6c4`; inspirations=`0550a97c`, `2332149d`

## Why this mutation
I adopted a balanced approach by preserving the robust multi-factor ensemble from the under-explored parent while introducing turnover-optimizing decay and macro-regime filtering to address the identified performance stagnation. This combination aims to capture structural alpha through microstructure anomalies while minimizing turnover costs and adapting to market regime shifts.

## Insights used
- [turnover_optimization]
- [macro_filtering]
- [mechanism_expansion]

## Concrete changes from the parent
1. **Integrated a continuous macro-regime filter using a tanh-scaled USDRUB trend to replace the previous binary gate.** — Binary gates are fragile and drop information; using a tanh(scaling_factor * trend) ensures a smooth transition between regimes, allowing the signal to adapt proportionally to macro risk.
2. **Combined microstructure and momentum indicators using ranked ensemble features with exponential decay weights.** — Replacing static sums with ranked components prevents extreme outliers from dictating the cross-section, while exponential decay improves responsiveness to recent information compared to fixed-window DECAYLINEAR.

