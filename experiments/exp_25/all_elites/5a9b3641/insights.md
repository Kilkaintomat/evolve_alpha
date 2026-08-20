# Factor `5a9b3641` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ed282f42`; explore=`bc8dc20f`; inspirations=`8a49ffde`, `90b6f0ab`

## Why this mutation
The current mechanism suffers from high turnover and low autocorrelation. I am introducing a decay-weighted momentum and relative-volume-scaled VWAP divergence to stabilize ranking while incorporating overnight gap information to increase mechanism diversity.

## Insights used
- High signal turnover (211.4) significantly erodes fitness through the 0.529 penalty. Reduce churn by applying a decay operator (e.g., DECAYLINEAR) to the momentum and divergence components to stabilize the ranking.
- Factor autocorrelation (0.479) is too low for a stable long-only book, leading to high transaction costs. Target an autocorrelation > 0.8 by blending the current signal with its own past values.
- The factor ignores overnight gaps. Introduce an open/close decomposition (e.g., (open - close.shift(1))/close.shift(1)) to capture overnight risk premia, increasing the diversity of the mechanism beyond standard momentum.

## Concrete changes from the parent
1. **Applied DECAYLINEAR to smooth signals and reduce turnover churn.** — High turnover penalty in current fitness makes raw signals unsustainable; decay operators provide smoother, more persistent rank-stable factors.
2. **Incorporated an overnight gap signal (open relative to previous close) to signal decomposition.** — Integrating overnight price action captures distinct risk premia, adding structural diversity beyond simple closing price momentum.
3. **Blended current signal with historical state to increase rank autocorrelation.** — Low autocorrelation (0.479) causes high transaction costs; mixing with past signals increases stability and reduces churn without losing alpha.

