# Factor `0f449d28` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`88a25a35`; explore=`dc22626e`; inspirations=`3d70a220`, `55bfd973`

## Why this mutation
This evolution combines the robust idiosyncratic momentum of the liquid universe with a regime-aware volatility filter to improve the signal's information quality. By replacing excessive EMA smoothing with a rank-weighted volatility scaling, we address the harmful signal turnover and rigidity identified in the lineage while maintaining market-neutral properties.

## Insights used
- High factor_autocorr_raw (0.996) and signal_turnover_ann (185.6) indicate excessive smoothing. The factor is too rigid. Replace EMA(20) with a shorter window or decay mechanism to improve agility.
- Introduce a macro-conditioned tilt using USDRUB or Brent trends to adjust the factor's sensitivity to market regimes, helping the factor persist through changing volatility environments.
- Replace with a rank-based measure or scale by volatility to normalize exposure across the cross-section.

## Concrete changes from the parent
1. **Replaced excessive EMA smoothing with a rank-based volatility scaling for signal normalization.** — High autocorrelation and turnover were driven by rigid EMA smoothing; using cross-sectional ranking on volatility-scaled components stabilizes the alpha distribution and improves signal agility.
2. **Incorporated USDRUB trend as a macro-regime filter to adjust factor weights.** — Integrating exogenous macro data allows the factor to adapt its sensitivity to market conditions, providing a mechanism that persists across different economic regimes.

