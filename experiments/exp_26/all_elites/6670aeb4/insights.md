# Factor `6670aeb4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9ebba314`; explore=`42ed2420`; inspirations=`6cc6b4b1`, `6adf92eb`

## Why this mutation
Acting on the excessive turnover and style-cloning issues, I combined the robust liquidity-shock mechanism with a macro-conditioned regime gate using USDRUB. By increasing the EMA smoothing window and adopting a DECAYLINEAR approach, I expect to improve signal persistence and rank IC stability while reducing churn.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [parameter_tuning][beneficial][medium]

## Concrete changes from the parent
1. **Increased signal smoothing by extending the final EMA window from 20 to 60 and utilizing DECAYLINEAR.** — High turnover (65.6) and autocorrelation (0.939) suggest the signal is too responsive to noise; increasing the smoothing window reduces transaction costs and aligns the strategy with structural trends.
2. **Incorporated a USDRUB-based macro regime gate as a multiplicative factor.** — Existing alpha is purely endogenous; adding exogenous macro context filters out regimes where stock-specific momentum is dominated by currency-driven systemic volatility, helping diversify the signal.
3. **Reduced the reversal weight from 1.5 to 0.5 and normalized liquidity shocks relative to market cap.** — Balanced components prevent a single signal (reversal) from dominating the composite, and market-cap normalization prevents bias toward high-priced, potentially less liquid names.

