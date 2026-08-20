# Factor `191cfc9d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1437b029`; explore=`445c179b`; inspirations=`5c9da624`, `bff8937f`

## Why this mutation
I am replacing the unstable binary USDRUB regime and inefficient static weights with a continuous tanh-based regime signal and a robust, Z-scored multi-factor composition. This strategy addresses the harmful turnover and stability issues highlighted in the lineage while injecting a VWAP-deviation tactical component to improve microstructure-sensitive alpha.

## Insights used
- The factor relies on 0.4 * RANK(ret), which is a momentum clone.
- Factor autocorrelation is 0.978, indicating excessive stability.
- Introduce a VWAP-to-close deviation to capture intraday institutional execution pressure.
- Replace binary regime trigger with a continuous sigmoid or tanh mapping.
- Use a cross-sectional variance-based reweighting (ZSCOREs) instead of fixed scalar weights.

## Concrete changes from the parent
1. **Replaced binary USDRUB regime switch with a continuous tanh mapping of the smoothed macro trend.** — Binary triggers cause discrete, jarring shifts in factor exposure. A tanh-based transformation allows for a smoother, continuous transition in regime sensitivity, reducing churn while maintaining directional macro bias.
2. **Implemented adaptive Z-score-based composition instead of fixed scalar weights.** — Fixed weights assume constant signal quality across components. Z-score normalization ensures that individual factors are dynamically balanced by their cross-sectional variance, preventing high-variance/noisy components from dominating the signal.
3. **Introduced a VWAP-to-close deviation component to capture institutional price pressure.** — The original factor lacked tactical mean-reversion signals. Adding (close/vwap - 1) captures intraday liquidity imbalances, which provides a decorrelated source of alpha relative to trend-following components.

