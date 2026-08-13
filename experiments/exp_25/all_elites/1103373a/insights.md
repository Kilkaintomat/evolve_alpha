# Factor `1103373a` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`2b6d91ef`; explore=`cd906b01`; inspirations=`d2521ab1`, `539448df`

## Why this mutation
The parent program suffers from excessive turnover and noise due to high-frequency components. By replacing the fast SLOPE_T trend with a slower, rank-based momentum measure and incorporating a volume-price divergence mechanism (Amihud-like), we stabilize the factor and reduce style correlation with standard momentum clones.

## Insights used
- turnover_optimization
- mechanism_diversification
- parameter_tuning

## Concrete changes from the parent
1. **Replaced high-frequency trend estimation (SLOPE_T) with a longer-window rank-based momentum to filter noise and stabilize ranking.** — High-frequency trends introduce excessive signal churn (turnover = 184.7); a longer rank-based momentum provides more persistent alpha signals with lower turnover.
2. **Introduced a liquidity-conditioned volume-price divergence factor using rank-correlations.** — Incorporating volume-price divergence adds a microstructure dimension orthogonal to pure price momentum, helping to lower style_max_corr and improve diversification.
3. **Implemented non-linear volatility scaling via SIGNEDPOWER log-transform on return dispersion.** — Standard TS_STD scaling was noisy and contributed to high turnover; dampened, non-linear scaling effectively prioritizes stable assets during high volatility regimes without amplifying jitter.

