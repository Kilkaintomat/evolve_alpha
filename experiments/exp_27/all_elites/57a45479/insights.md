# Factor `57a45479` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`b12578d6`; explore=`912df488`; inspirations=`3936fa58`, `481f8e50`

## Why this mutation
I am combining the robust microstructure features of the high-performing parent with a new liquidity-adjusted macro-tilt to address the identified turnover and style-cloning issues. The cross-sectional balance is improved by using Parkinson-volatility-normalized intraday pressure while specifically mitigating the high turnover observed in the lineage.

## Insights used
- [turnover_optimization] harmful high: Current turnover (signal_turnover_ann=38.3) is too high
- [mechanism_design] beneficial high: Incorporate intraday microstructure features like the high/low range
- [threshold_tuning] harmful high: Style correlation (0.805) indicates the factor is a clone of momentum

## Concrete changes from the parent
1. **Introduced a non-linear turnover reduction mechanism by applying a power-law transformation (abs(x)**0.5) to the raw signal.** — This reduces sensitivity to extreme noise-driven price moves, dampening signal turnover and improving autocorrelation stability without discarding the directional information of the underlying alpha.
2. **Replaced simple momentum/pressure components with a Parkinson-volatility-normalized intraday pressure feature and an overnight gap component.** — Parkinson volatility provides a more robust scaling of intraday pressure than standard deviation, and including the overnight gap captures information flow missing from the pure intraday signal.

