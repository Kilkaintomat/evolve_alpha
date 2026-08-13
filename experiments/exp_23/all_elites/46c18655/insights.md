# Factor `46c18655` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6303431d`; explore=`995c005f`; inspirations=`fcc75cf5`, `4022a3e0`

## Why this mutation
I am shifting the mechanism from a high-turnover volatility signal to a more robust microstructure-based approach by incorporating the overnight gap and increasing the decay window. This strategy leverages the beneficial insight regarding overnight information leakage while mitigating the harmful signal-turnover penalty observed in the parent.

## Insights used
- strategy_mutation[harmful][high]: The signal has extremely high turnover (230.7) and low autocorrelation (0.039), leading to a heavy fitness penalty (0.577). Increase the DECAYLINEAR window significantly beyond 10 days to stabilize the ranking.
- mechanism_design[beneficial][medium]: Implement an overnight-to-intraday gap signal (Open/Close ratio). The current mechanism relies purely on intraday high/low, ignoring overnight information leakage which is often idiosyncratic.

## Concrete changes from the parent
1. **Increase signal smoothing window and incorporate an overnight gap component; specifically changed DECAYLINEAR window from 10 to 60 days.** — Increasing the smoothing window significantly reduces signal turnover, lowering the turnover regularizer penalty. The overnight gap captures idiosyncratic information not present in intraday price action, which improves the signal's information content.
2. **Use ZSCORE of log-volume instead of raw log-volume scaling; replacing LOG(v+1e-6) with ZSCORE(LOG(v+1e-6)).** — ZSCORE normalization is more robust to cross-sectional outliers than raw logarithmic scaling, ensuring that illiquid assets or extreme volume days do not disproportionately bias the cross-sectional ranking.

