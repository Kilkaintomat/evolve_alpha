# Factor `910a7371` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`539448df`; explore=`e66a910d`; inspirations=`d2521ab1`, `7a2e97e7`

## Why this mutation
I replaced the momentum-based alpha with a microstructure-based liquidity-beta interaction to escape saturation and address high correlation with style anchors. By introducing intraday range-based volatility, the model now targets idiosyncratic liquidity shocks rather than trend persistence, directly addressing the style_max_corr issue.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][beneficial][high]
- [turnover_tuning][fragile][medium]

## Concrete changes from the parent
1. **Replaced momentum-based alpha with a microstructure liquidity-beta interaction using Parkinson range volatility.** — The original model was a momentum-volume clone. Using (high-low)/close range as a volatility-adjustment mechanism captures regime-dependent spread friction, creating an idiosyncratic signal that is not correlated with traditional trend factors.
2. **Implemented residuals against market returns to isolate idiosyncratic liquidity alpha.** — Residualizing the microstructure pressure against market returns ensures the signal reflects fundamental stock-specific liquidity dynamics rather than beta-driven market noise, improving RankIC stability.
3. **Adjusted signal smoothing to balance information decay and execution costs.** — Reducing the decay horizon while maintaining a rank-based smoothing structure lowers the turnover regularizer penalty, specifically targeting the high turnover observed in the parent's autocorrelation diagnostics.

