# Factor `1020b9a0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7d327e23`; explore=`5b95acb5`; inspirations=`48bf0958`, `ec73771f`

## Why this mutation
This mutation introduces a path-quality filter based on Price-Range R^2 to address the inconsistent performance (negative Martin ratio) while maintaining the structural momentum mechanism of the parent. I also integrated an intraday return decomposition gated by volume to reduce dependence on common momentum signals, directly addressing the crowding/style-correlation issue.

## Insights used
- [strategy_mutation][beneficial][high]: Style correlation (0.698) is relatively high. Introduce an overnight gap vs intraday return decomposition (open-to-close) to distance the mechanism from standard residual momentum clones.
- [strategy_mutation][fragile][medium]: Martin ratio is negative (-2.703) despite positive net PnL, indicating inconsistent performance and deep drawdowns. Integrate a volatility-of-volatility or trend-quality (R^2) filter to improve stability during regimes.

## Concrete changes from the parent
1. **Integrated a path-consistency filter using rolling R^2 of the adjusted price trend.** — High drawdowns and poor Martin ratio suggest the momentum signal is firing in unstable regimes. Filtering by R^2 favors assets with cleaner, more linear paths, improving risk-adjusted returns.
2. **Decomposed returns into overnight gap and intraday components with volume-weighting.** — Separating these components helps differentiate the signal from simple aggregate momentum, reducing style correlation with the crowded momentum pool.

