# Factor `aa5e0641` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fbb84f6c`; explore=`0236828a`; inspirations=`833eb758`, `c3dd2a89`

## Why this mutation
The signal was suffering from excessive turnover (87.3) and inconsistent alpha due to high-frequency microstructure noise, evidenced by the negative Martin ratio. By replacing the rapid EMA(15) with a longer-horizon DECAYLINEAR(30) and incorporating turnover-based normalization, we improve the signal's information horizon and reduce transaction cost leakage while preserving the microstructure-sensitive core.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][beneficial][medium]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Increased signal smoothing horizon from 15-day EMA to 30-day DECAYLINEAR.** — Short-term EMA(15) was causing high churn and noise sensitivity. DECAYLINEAR(30) provides a more stable decay profile that favors persistent microstructure signals over daily spikes, directly addressing the high signal turnover.
2. **Incorporated turnover-ratio-based normalization of the Amihud illiquidity metric.** — Normalizing the Amihud metric by the turnover ratio (volume/shares outstanding) removes dependency on raw volume, allowing the factor to compare microstructure frictions consistently across large and small-cap stocks.

