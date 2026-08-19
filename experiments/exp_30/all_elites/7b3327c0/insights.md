# Factor `7b3327c0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`88a25a35`; explore=`dc22626e`; inspirations=`3d70a220`, `c175950c`

## Why this mutation
The previous factor suffered from excessive signal smoothing and rigid static weighting, leading to high autocorrelation and poor performance. I introduced a volume-weighted residual momentum core and replaced static weights with a dynamic, rank-based combination to capture microstructure dynamics more efficiently.

## Insights used
- [strategy_mutation][harmful][high]: High factor_autocorr_raw (0.996) and signal_turnover_ann (185.6) indicate excessive smoothing.
- [strategy_mutation][beneficial][medium]: Incorporate an Amihud illiquidity proxy to weight names.
- [strategy_mutation][beneficial][medium]: Introduce a macro-conditioned tilt using USDRUB trends to adjust the factor's sensitivity.

## Concrete changes from the parent
1. **Replaced excessive EMA-based smoothing with a faster, rank-based decay mechanism and introduced dynamic liquidity weighting.** — High autocorrelation (0.996) indicated stale signals. By using rank-based weighting and faster decay, the factor becomes more responsive to intraday microstructure changes.
2. **Integrated an Amihud-style illiquidity proxy (abs(ret)/value) and a USDRUB macro-trend tilt.** — These additions condition the alpha on market environment (FX) and liquidity constraints, helping the factor maintain persistence across different volatility regimes.

