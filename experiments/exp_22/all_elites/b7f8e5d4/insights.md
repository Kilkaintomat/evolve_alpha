# Factor `b7f8e5d4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`09e4f087`; explore=`fb0db57f`; inspirations=`92c58a5c`, `412d13d1`

## Why this mutation
I am introducing a 'Volume Concentration' feature to capture institutional intensity and replacing the static Amihud ranking with a dynamically normalized idiosyncracy measure. These changes address the identified limitations in microstructure and signal stability while preserving the proven trend-following mechanism.

## Insights used
- feature_engineering
- parameter_tuning
- strategy_mutation

## Concrete changes from the parent
1. **Introduction of a volume concentration signal (value / TS_MEAN(value, 20)) and normalization of the Amihud illiquidity metric.** — Volume concentration identifies institutional flow intensity, while normalized Amihud isolates idiosyncratic liquidity shocks relative to local norms. This combination improves the factor's ability to identify meaningful microstructure friction versus noise.
2. **Reduced the lookback window for volatility dampening and signal smoothing.** — Switching from 252 to 63-bar windows for risk-adjustment (vol_dampener) makes the factor more responsive to recent market volatility shifts, which current parent lineage indicates is necessary for catching regime-specific alpha.

