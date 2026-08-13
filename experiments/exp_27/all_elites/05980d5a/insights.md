# Factor `05980d5a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e8386fe8`; explore=`70727224`; inspirations=`598c0f6a`, `cd6c843f`

## Why this mutation
I am replacing the unstable power-based mechanism of the parent with a conditioned price-volume interplay model, utilizing USDRUB macro trends to stabilize the signal and reduce churn. By incorporating Parkinson range volatility and volume-price residuals, the new factor leverages cross-sectional rank targets while maintaining a lower turnover profile suitable for beta-neutral books.

## Insights used
- [strategy_mutation][harmful][high]: The exponentiation in (t1 ** t2) is highly unstable and causes extreme rank volatility. The signal turnover is excessive at 197.2, penalizing fitness. Replace exponentiation with a linear combination or rank-based weighting.
- [strategy_mutation][beneficial][high]: The low RankIC (0.0051) suggests the current anomaly lacks persistent predictive power. Incorporate exogenous context like USDRUB or brent trends to condition factor directionality and improve beta-neutral book performance.
- [turnover_optimization][rigid][high]: Signal turnover (65.6) is significantly higher than the 10x target for slow rankings. Excessive churn reduces fitness via the regularizer. Reduce EMA window or use less sensitive signals.

## Concrete changes from the parent
1. **Replaced unstable exponentiation with a linear combination of liquidity and macro-conditioned price signals.** — The original power-based combination was extremely sensitive to noise, causing excessive turnover (197.2). A linear combination allows for more controlled signal weighting and improved rank stability.
2. **Integrated USDRUB trend as a conditioning macro signal.** — The low RankIC suggests the alpha needs context to differentiate regimes. USDRUB trends in MOEX are strongly correlated with liquidity shocks, providing a structural basis for the factor.
3. **Applied cross-sectional ZSCORE after smoothing to enforce stationarity.** — ZSCORE normalization ensures the factor remains well-behaved for beta-neutral projection, mitigating the structural noise introduced by raw inputs.

