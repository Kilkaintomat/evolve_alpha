# Factor `cc57651a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`dd48bcef`; explore=`4aeba9c9`; inspirations=`45f1e0d9`, `78aed7bd`

## Why this mutation
This evolution combines the robust dual-window flow proxy and microstructure decomposition with a path-quality filter to address the signal-turnover and decay issues identified in the lineage. By introducing a Parkinson-volatility-conditioned interaction, we target structural alpha persistence while maintaining conservative turnover through a 60-bar EMA.

## Insights used
- [strategy_mutation][harmful][high]: The signal information horizon (ic_decay_horizon_raw=1.0) is extremely short, leading to high turnover.
- [threshold_tuning][harmful][high]: Signal turnover (22.7) is significantly higher than target (<10).
- [strategy_mutation][fragile][high]: Noise filter (Parkinson volatility) is currently inverted (1/vol).

## Concrete changes from the parent
1. **Integrated a multi-window flow proxy with a non-linear composite interaction and Parkinson volatility conditioning.** — Replacing the short-horizon raw signals with a dual-window institutional flow proxy (15+60 day) improves information decay. Multiplying by a volatility-dispersion-based filter (Parkinson range) rather than inverting it allows the model to differentiate alpha strength across regimes, addressing the poor RankIC while keeping turnover low via a 60-bar EMA.

