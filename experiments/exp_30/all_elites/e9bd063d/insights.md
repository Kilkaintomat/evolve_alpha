# Factor `e9bd063d` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`cf3b6caa`; explore=`63cc1482`; inspirations=`88afc093`, `3439c8da`

## Why this mutation
The existing factor shows high turnover and sensitivity to noise. I am replacing the macro-correlation mechanism with a liquidity-conditioned price pressure indicator, incorporating abnormal volume to confirm price discovery and EMA smoothing for persistence.

## Insights used
- [mechanism_mutation][harmful][high]
- [turnover_regularization][fragile][high]
- [parameter_tuning][beneficial][low]

## Concrete changes from the parent
1. **Replaced macro-correlation with a volume-weighted price pressure indicator (VWAP/Close - 1).** — Correlation signals lack residual alpha; institutional accumulation/distribution patterns (VWAP/Close) provide a more direct microstructure-based price discovery signal.
2. **Integrated abnormal volume (volume / 20-day mean volume) to condition the price pressure signal.** — Conditioning on volume confirms the importance of price divergence, filtering out low-conviction noise and improving the Sharpe ratio.
3. **Increased EMA smoothing window to 60 bars and standardized on arithmetic returns.** — Longer smoothing reduces signal churn (turnover) to improve execution cost efficiency, while arithmetic returns align better with forward return calculations.

