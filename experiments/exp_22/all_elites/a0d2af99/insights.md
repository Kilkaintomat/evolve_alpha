# Factor `a0d2af99` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fcb96177`; explore=`2720ecec`; inspirations=`17461277`, `bb63e9c3`

## Why this mutation
This mutation preserves the macro-regime-aware trend mechanism while addressing turnover and signal-noise issues identified in the lineage. By introducing a gap-based component and reducing lookback windows for microstructure, the signal gains orthogonality and better responsiveness to recent market conditions.

## Insights used
- strategy_mutation[beneficial][high]
- new_mechanism[beneficial][high]
- threshold_tuning[rigid][medium]

## Concrete changes from the parent
1. **Incorporated an overnight gap signal (open-to-previous-close) to capture microstructure inefficiencies.** — Overnight price moves often contain unique information diffusion patterns distinct from daytime residual momentum, adding an orthogonal alpha source.
2. **Reduced lookback windows for Corwin-Schultz friction and volatility scaling from 252 days to 60 days.** — Shorter lookbacks allow the signal to adapt to current liquidity and volatility regimes, reducing the 'sluggishness' that caused high autocorrelation in older versions.
3. **Applied EMA smoothing to the final combined signal rank.** — Adding temporal smoothing to the final rank significantly lowers signal turnover, directly reducing the turnover regularizer and improving net fitness.

