# Factor `547c4334` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7d4f9eaa`; explore=`836764eb`; inspirations=`7c38b3b4`, `2ea89340`

## Why this mutation
The prior mechanism suffered from excessive turnover due to noisy microstructure proxies; this mutation introduces structural lead-lag indicators (beta-residual) and liquidity-conditioned turnover control to align with high-fitness structural anomalies. I transitioned from simple additive signals to a more stable rank-based composite, specifically replacing high-churn volatility proxies with lagged return interaction to improve the information horizon.

## Insights used
- The signal turnover (118.3) is too high for the regularizer, hurting fitness. Increase EMA window (e.g., to 20 or 40) to force slower, more stable long-term factor positioning.
- The factor ignores macro context. Integrate USDRUB or Brent trends as a multiplier for the 'pressure' component to improve performance during regime shifts.
- Incorporate cross-sectional lead-lag (beta to lagged market moves) or overnight gap behavior (close-to-open vs open-to-close returns) to move away from congested momentum/reversal styles.

## Concrete changes from the parent
1. **Replaced short-term volatility-weighted pressure with a structural lead-lag signal and macro-contextual multiplier.** — Moving from high-churn volatility proxies to macro-conditioned lead-lag signals reduces signal sensitivity to transitory noise, improving the rank autocorrelation and lowering turnover penalty.
2. **Increased signal smoothing from 10-period EMA to 40-period EMA.** — Extending the smoothing window forces the model to capture persistent multi-day trends rather than intraday anomalies, which is essential for reducing the signal turnover to sustainable levels.

