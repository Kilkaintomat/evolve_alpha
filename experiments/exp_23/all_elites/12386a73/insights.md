# Factor `12386a73` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`57dfbefd`; explore=`e0684924`; inspirations=`7d7e9a87`, `71884152`

## Why this mutation
This mutation preserves the macro-regime conditioning of the parent while introducing a refined liquidity-weighted microstructure signal (Amihud-based) to reduce turnover and enhance structural alpha. By replacing the noisy raw volume ratio with a liquidity-adjusted price-position metric and applying ZSCORE, it ensures market-neutrality and improves RankICIR stability.

## Insights used
- The signal turnover is high (90.3), penalizing fitness. Use stronger smoothing or longer DECAYLINEAR windows to reduce rank churn and improve the regularized fitness score.
- The current signal uses raw price position which is style-adjacent. Introduce a cross-sectional ZSCORE to the final output to ensure the factor is genuinely market-neutral.
- Introduce a liquidity-weighted mechanism using Amihud illiquidity proxy (returns/volume) instead of simple relative volume to capture microstructure frictions that persist across market regimes.

## Concrete changes from the parent
1. **Implemented a liquidity-adjusted microstructure signal using the Amihud proxy to replace simple volume conditioning.** — Simple volume ratios are prone to outliers. Using returns divided by volume provides a more stable, microstructure-aware measure of liquidity pressure, which helps isolate persistent inefficiencies over transient noise.
2. **Applied cross-sectional ZSCORE to the final factor output.** — Standardizing the output ensures the factor is market-neutral and robust across different volatility regimes, preventing style-adjacent biases from dominating the ranking.
3. **Extended signal smoothing using 40-day DECAYLINEAR to improve signal inertia.** — High autocorrelation and turnover indicate the need for longer memory in the signal. Extending the decay window reduces daily reshuffling, thereby lowering the turnover regularizer penalty.

