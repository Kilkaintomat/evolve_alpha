# Factor `20c35bd8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`65233e62`; explore=`93ce58da`; inspirations=`64e7c772`, `1628c358`

## Why this mutation
I am replacing the MACD momentum derivative with a liquidity-aware price-volume divergence mechanism. By integrating the Amihud liquidity measure and a volatility-scaled price-volume factor, I aim to lower style correlation with momentum while capturing MOEX-specific microstructure patterns that minimize turnover and improve recency-weighted fitness.

## Insights used
- new_mechanism
- policy_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Replaced price-momentum derivatives with cross-sectional liquidity and vol-adjusted price divergence; specifically used Amihud-proxy (value/volume relationship) and abnormal volume scaling.** — This change reduces correlation with crowded momentum styles and taps into structural MOEX anomalies where price impact on low volume is informative, directly addressing the fitness goal of capturing stock-specific skill rather than market-driven momentum.
2. **Introduced a volatility-scaling layer on the factor output using a rolling standard deviation normalization.** — Dampening extreme signal values by recent volatility improves the Martin ratio and reduces the likelihood that high-turnover 'jittery' assets dominate the portfolio, which had previously caused excess drawdowns.

