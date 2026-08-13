# Factor `a0c195f1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4bfed465`; explore=`f37bc735`; inspirations=`fcc75cf5`, `99a7078b`

## Why this mutation
The factor is currently suffering from high signal turnover due to a responsive but noisy signal construction. By increasing the smoothing window and introducing an EMA-based rank normalization, we dampen signal volatility and improve the signal's information decay time, directly addressing the turnover regularizer deficit.

## Insights used
- [strategy_mutation][harmful][high]: High turnover (128.2) significantly impacts fitness (turnover_reg: 0.321). The factor is too fast, reacting to 6-day correlations. Incorporate decay or low-pass filtering to improve autocorrelation and reduce turnover costs.
- [strategy_mutation][fragile][medium]: Current ICIR (0.086) is low relative to raw factor performance, suggesting high signal noise. Introduce an exponential moving average (EMA) on the final ranking to smoothen cross-sectional transitions and lower churn.
- [policy_bias_optimization][harmful][high]: The beta-neutral book (B2) performs poorly (-0.0748 PnL). Reduce reliance on 252-day beta; shorter-term (60-day) beta is more adaptive to regime shifts.

## Concrete changes from the parent
1. **Increased the smoothing horizon for price-volume interplay and reduced the beta-neutralization window.** — Extending the DECAYLINEAR window from 6 to 120 bars forces the factor to capture persistent price-volume anomalies rather than transient noise. Shortening the REGBETA window from 252 to 60 bars enables the neutralization to adapt faster to changing regime-specific market sensitivities.
2. **Implemented post-normalization signal smoothing using EMA on ranks.** — Applying an EMA on the cross-sectional ranks significantly reduces signal churn (lowers annual turnover) and smooths transitions between ranks, which improves the ICIR by filtering out microstructure-induced daily flips.

