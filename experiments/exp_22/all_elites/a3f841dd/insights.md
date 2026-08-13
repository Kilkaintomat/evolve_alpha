# Factor `a3f841dd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`42b30ffc`; explore=`a39b3294`; inspirations=`eaff599d`, `900f0de6`

## Why this mutation
I am introducing a regime-aware volatility normalizer by replacing static scaling with a rolling 20-day volatility proxy, while simultaneously improving signal responsiveness. This addresses the high turnover and inconsistent performance (martin_recency) observed in lineage by dynamically scaling the momentum component and adding an intraday range factor.

## Insights used
- Turnover regularizer is high (signal_turnover_ann=44.0). The current DECAYLINEAR(20) is too slow for the alpha decay, resulting in high churn relative to signal persistence. Reduce DECAYLINEAR window to 5-10.
- The current signal lacks intraday information. Add a daily 'intraday range' factor (high - low) / close to capture volatility-based reversals, which are currently underexplored in the archive.
- Low ICIR (0.117) suggests noise in the composite signal. Swap simple summation for weighting based on the inverse of the rolling 20-day standard deviation of each component.

## Concrete changes from the parent
1. **Replaced static signal aggregation with rolling volatility-inverse weighting and added an intraday reversal component.** — Weighting components by their inverse volatility reduces the impact of noisy signals. The intraday range (high-low/close) captures microstructure mean-reversion, which differentiates this factor from pure momentum.
2. **Reduced DECAYLINEAR smoothing window from 20 to 8.** — Shortening the smoothing window makes the factor more responsive to rapid alpha decay, helping it capture short-term microstructure reversals before they vanish.

