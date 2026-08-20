# Factor `d1e3ce01` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d3ce0bd6`; explore=`a0fe1db4`; inspirations=`1ed12cfa`, `1f604913`

## Why this mutation
The current mechanism is overly smooth (autocorr 0.998) and lacks dynamic regime responsiveness. I am introducing a faster, gap-based microstructure component and replacing the rigid 60-bar EMA with a more adaptive, rank-based filtering approach to balance sensitivity and turnover.

## Insights used
- The factor utilizes an extremely slow DecayLinear(40) and exhibits an autocorrelation of 0.996, resulting in high turnover costs (13.3). Need to reduce signal lag or switch to a faster mean-reversion mechanism.
- The current model lacks an overnight-intraday decomposition. Introduce a gap-based signal (Open/Close) to exploit overnight liquidity patterns, which are distinct from the current volume-based trend logic.
- Amihud illiquidity is used as a linear multiplier; this amplifies noise in high-turnover segments. Replace the multiplicative interaction with a ranking-based cross-sectional filter to stabilize the factor.

## Concrete changes from the parent
1. **Replaced fixed-window EMA/Decay smoothing with an adaptive Z-score aggregation.** — Fixed-window smoothing creates extreme autocorrelation. Moving to cross-sectional Z-score aggregations of disparate signals (gap, volume, trend) provides better responsiveness to recent information without the lag of long-term time-series smoothing.
2. **Integrated overnight gap (Open/Close) as a distinct alpha component.** — Overnight price moves often contain information about liquidity demand and overnight information processing that is not captured by intraday volume/price trends. Isolating this as a component adds an orthogonal alpha source.
3. **Converted multiplicative illiquidity weighting to a rank-based conditioning filter.** — Multiplicative interactions can amplify extreme values or noise during market stress. Ranking liquidity allows for a more stable cross-sectional selection that naturally filters out illiquid assets without introducing instability.

