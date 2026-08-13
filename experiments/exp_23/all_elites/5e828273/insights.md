# Factor `5e828273` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`77afc7ee`; explore=`0150167a`; inspirations=`cf3d1828`, `8b9d3c7a`

## Why this mutation
I am transforming the high-turnover boolean comparison signal from Parent 2 into a continuous, beta-neutralized, and smoothed alpha factor. This approach leverages the microstructure insight of Parent 1 and the need for structural anomaly detection to improve IC robustness while drastically reducing turnover.

## Insights used
- [strategy_mutation][harmful][high]: The current mechanism relies on a binary boolean comparison leading to high turnover (92.0). Replace binary logic with continuous Ranking or Z-score normalization to smooth the signal and reduce turnover costs.
- [signal_decomposition][fragile][high]: The factor ignores market-wide context (IMOEX). Include beta-neutralization by subtracting the regression of the signal against mkt_ret, which is currently missing and likely contributes to the negative Sharpe (-0.365).
- [turnover_regularization][harmful][high]: Factor signal_turnover_ann (92.0) is excessively high, resulting in a fitness penalty of 0.23. Apply DECAYLINEAR or EMA to the final factor to increase rank_autocorr and stabilize daily signals.

## Concrete changes from the parent
1. **Replaced binary boolean logic with a continuous price-volume divergence indicator; transformed the raw signal using Z-score normalization.** — Binary signals cause excessive churn. Continuous metrics allow for a smoother transition of weights, which is essential for reducing the turnover regularizer and improving the RankIC.
2. **Implemented explicit beta-neutralization of the generated alpha factor.** — Market-residual returns are the target metric. Neutralizing the signal against mkt_ret ensures that the factor captures stock-specific skill rather than broad market beta.
3. **Applied a 60-bar DECAYLINEAR smoothing to the final alpha signal.** — Increasing the memory of the factor reduces noise-driven daily churn and stabilizes the RankIC over time, addressing the high signal_turnover_ann observed in the parent.

