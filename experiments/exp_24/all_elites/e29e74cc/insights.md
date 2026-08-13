# Factor `e29e74cc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e1cb71b4`; explore=`5674f80f`; inspirations=`82651b54`, `526c8d38`

## Why this mutation
I integrated a liquidity-beta interaction term to refine the liquidity-sensitive ranking quality while significantly extending the smoothing horizon to lower annual turnover and autocorrelation. This dual approach addresses the high signal-turnover penalty (46.0) while leveraging the proven Corwin-Schultz mechanism for better rank-consistent alpha.

## Insights used
- [strategy_mutation][beneficial][high]: Turnover is currently 46.0, triggering a 0.115 penalty. Increasing DECAYLINEAR windows beyond 504 or applying stronger EMA smoothing will lower rank autocorrelation, reducing trading costs and regularizer impact.
- [strategy_mutation][beneficial][high]: Corwin-Schultz effectively captures liquidity-driven cost pressure. Add an Amihud illiquidity interaction term to further refine the 'liquidity_factor' signal and improve the cross-sectional ranking quality.
- [parameter_tuning][rigid][medium]: The regime_mask uses a 20-day market momentum window divided by 60-day volatility. This is rigid. Parameterize these windows or use a binary regime switch based on market trend sign.

## Concrete changes from the parent
1. **Implemented a combined liquidity-beta interaction term by scaling the Corwin-Schultz spread with an Amihud illiquidity proxy.** — Combining two liquidity-based metrics creates a more robust signal for liquidity-driven alpha. This reduces style correlation and sharpens the cross-sectional ranking.
2. **Increased signal smoothing windows to 504 and 756 bars using a combination of DECAYLINEAR and EMA.** — Longer smoothing windows directly address the high turnover penalty by increasing the signal's persistence, which reduces the churn that frequently hits long-only books.
3. **Replaced fixed-window regime filtering with a trend-based switch.** — Replacing rigid rolling-window ratios with a trend-based sign signal creates a more stable, less hyper-reactive regime filter, reducing signal noise during choppy market conditions.

