# Factor `06fa9f94` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6736f803`; explore=`ae4cf445`; inspirations=`573d82a3`, `05d678b1`

## Why this mutation
This mutation preserves the high-performing residual momentum core while addressing the turnover regularizer penalty via increased smoothing and structural signal refinement. By replacing the noisy Parkinson range with a more robust realized volatility measure and introducing an overnight vs. intraday momentum component, we enhance the factor's information content while keeping style correlation low.

## Insights used
- The signal turnover (83.5) is high, heavily penalizing fitness. The current 5d smoothing is insufficient; increase the decay window of DECAYLINEAR to 20-40 days to stabilize the ranking and reduce turnover regularizer impact.
- Explore 'overnight' vs 'intraday' momentum. Add a component based on the difference between overnight return and intraday return to capture microstructure mean-reversion anomalies distinct from the current residual trend components.
- The beta estimation window (20d) is quite short, potentially leading to noisy residual returns. Extend this to 63d to capture a more stable beta estimate for residual return calculation.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 5 to 30 days to reduce high-frequency churn.** — High turnover incurs a direct 0.0025 penalty per unit, significantly impacting fitness. Extending the smoothing window stabilizes the ranking, reduces trading costs, and improves long-term alpha capture.
2. **Extended the beta estimation window for residual returns from 20 to 63 days.** — A 20-day beta is highly volatile, which adds noise to the residual return calculation. A 63-day window provides a more stable estimate of the systematic component, leading to purer alpha signals.
3. **Added an overnight-vs-intraday momentum feature.** — Microstructure research indicates that overnight price changes often exhibit different mean-reversion properties than intraday trends. This adds an independent source of information to the composite signal.

