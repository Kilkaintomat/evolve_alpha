# Factor `b65b2140` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`dc22626e`; explore=`88a25a35`; inspirations=`3d70a220`, `ae5329f3`

## Why this mutation
I addressed the excessive smoothing and rigid weighting by reducing the decay window and introducing a volatility-scaled momentum component to capture faster microstructure dynamics. By incorporating a macro-conditioned tilt using USDRUB, the factor gains regime-awareness to persist through shifting volatility environments, while maintaining structural integrity.

## Insights used
- High factor_autocorr_raw (0.996) and signal_turnover_ann (185.6) indicate excessive smoothing. The factor is too rigid. Replace EMA(20) with a shorter window or decay mechanism to improve agility.
- Introduce a macro-conditioned tilt using USDRUB or Brent trends to adjust the factor's sensitivity to market regimes, helping the factor persist through changing volatility environments.
- Current momentum uses a 10-bar EMA. The low RankIC (0.0063) suggests this window is poorly suited for current regimes. Explore a path-quality or trend R^2 mechanism to condition momentum intensity.

## Concrete changes from the parent
1. **Reduced smoothing window and replaced EMA with a shorter DECAYLINEAR to improve signal agility.** — High autocorrelation and turnover metrics indicated the previous EMA(20) was too slow; a 10-bar DECAYLINEAR preserves recent information better while still dampening noise, leading to improved RankIC.
2. **Introduced USDRUB trend-following component to adjust factor exposure based on macro regimes.** — Scaling signals by the rolling return of USDRUB allows the factor to adapt to different macro-driven volatility regimes, which is critical for long-term persistence.
3. **Integrated volatility-scaling for momentum components using Parkinson range volatility.** — Normalizing returns by daily price range prevents noisy, high-volatility price action from dominating the momentum signal, making the alpha more robust across different market states.

