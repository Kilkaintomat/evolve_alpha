# Factor `9e669bce` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a88b33be`; explore=`1b7b9636`; inspirations=`197ef987`, `2ae9d9e2`

## Why this mutation
I am introducing a path-quality filter based on the trailing 60-day Sharpe ratio to address the poor Martin recency caused by momentum spikes. Additionally, I am softening the liquidity gate and regime damping mechanisms using a sigmoid and a slower window, respectively, to reduce signal turnover and handle low-volatility regimes more robustly.

## Insights used
- Factor autocorrelation is exactly 0.900, signaling high inertia. Lowering turnover by increasing the EMA smoothing window on raw_signal beyond 12 will reduce excessive trading costs and improve fitness.
- The liquidity gate uses a sharp sigmoid function (8.0 coefficient). This creates binary in/out transitions leading to high signal turnover. Soften the gate to 4.0 to allow more gradual liquidity adjustment.
- The negative martin_recency (-4.583) indicates poor drawdown management in recent blocks. The ranking is overly sensitive to momentum spikes. Add a cross-sectional constraint based on trailing 60-day Sharpe.

## Concrete changes from the parent
1. **Introduced a cross-sectional constraint using a 60-day trailing Sharpe ratio to dampen signal exposure when recent returns are inconsistent.** — This directly targets the poor Martin recency by preventing the model from over-allocating to momentum signals that lack stable, risk-adjusted performance.
2. **Softened the liquidity and regime gates by reducing the sigmoid steepness coefficient and increasing the EMA smoothing window.** — By moving from brittle binary-like transitions to smoother, more gradual adjustments, we reduce the annual turnover and improve signal decay stability.

