# Factor `4a3fa1f3` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`89bf3595`; explore=`ccf2ccdc`; inspirations=`62849368`, `f7af19a5`

## Why this mutation
I am combining the microstructure-based close-to-vwap divergence mechanism with a volatility-weighted volume-conviction signal, while introducing a 5-day return reversal term to counteract the high autocorrelation (0.950) of the parent. By using a longer decay window for the volume component and a beta-neutralizing shift, I aim to lower turnover and improve the information horizon.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias][harmful][medium]
- [threshold_tuning][fragile][medium]

## Concrete changes from the parent
1. **Integration of a 5-day return reversal component to diversify the signal horizon.** — The original factor had a very high lag-1 autocorrelation (0.950), indicating style crowding and slow signals. Introducing a short-term reversal (5-day return) reduces this autocorrelation and provides a distinct, faster-moving alpha signal.
2. **Normalization of the divergence signal by a longer-window EMA of volatility and a slower volume-smoothing window.** — Signal turnover was high (35.0) in the parent. By moving from a short 10-bar EMA to a longer EMA/DECAYLINEAR window for volatility and volume, we smooth out high-frequency noise and reduce unnecessary trading activity.
3. **Application of a rolling beta-neutralization step.** — Aligning the factor with the beta-residual performance metric improves the rank_icir and ensures the alpha capture is not merely beta-driven.

