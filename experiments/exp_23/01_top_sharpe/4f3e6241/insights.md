# Factor `4f3e6241` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8c148e5c`; explore=`ba275127`; inspirations=`e33e220b`, `ead5b795`

## Why this mutation
This mutation introduces a Corwin-Schultz microstructure spread to capture hidden intraday liquidity dynamics while refining the regime-gate and EMA smoothing to balance signal responsiveness with turnover costs. By incorporating a more robust spread proxy alongside a dampened regime filter, we aim to improve both the RankICIR and the consistency of the drawdown performance.

## Insights used
- strategy_mutation
- policy_bias_optimization
- threshold_tuning

## Concrete changes from the parent
1. **Integrated a Corwin-Schultz spread proxy as a primary microstructure feature to better estimate intraday liquidity friction.** — Replacing static EMA of log-HL with a more dynamic microstructure proxy allows the factor to better distinguish between noise and liquidity-driven price movements, which is essential for reducing the drawdown depth seen in recent generations.
2. **Adjusted the regime_gate with a Gaussian-like damping function and increased liquidity-gate sensitivity.** — Over-reaction during high-volatility regimes was identified as a key driver of poor martin_recency. Using a smoother damping function and a stricter sigmoid threshold for the liquidity filter effectively stabilizes the ranking during periods of market stress.
3. **Optimized the final signal EMA smoothing window to 10 to better manage the trade-off between signal decay and turnover.** — Recent mutations showed that while shorter windows (8) improved responsiveness, they also inflated turnover significantly; a window of 10 provides a better balance for long-term fitness maintenance.

