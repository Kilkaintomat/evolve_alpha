# Factor `14c55e43` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`011484b2`; explore=`268c61e7`; inspirations=`174630f9`, `eaa1a380`

## Why this mutation
The current factor suffers from extreme style crowding and slow information capture. By integrating a price-volume divergence mechanism (microstructure-based institutional flow proxy) and neutralizing the liquidity-bias, we move away from saturated momentum signals toward a more structural, persistent anomaly.

## Insights used
- The current factor is too highly correlated with canonical style anchors (style_max_corr=0.994). Replace the simple Amihud/FX interaction with a more complex multi-factor mechanism involving microstructure noise or order flow.
- Introduce a measure of price-volume divergence, such as the correlation between daily returns and volume, to capture institutional flow pressure, moving away from simple liquidity-based factors.
- Factor autocorrelation is 1.0, indicating it is too slow to capture alpha. Reduce the 20-bar EMA smoothing window or incorporate a faster component like 5-day return variance to increase responsiveness.

## Concrete changes from the parent
1. **Implemented a microstructure-informed price-volume divergence signal using rolling correlation between returns and turnover.** — Replacing static liquidity metrics with the directional correlation of returns to volume flow provides a proxy for institutional conviction; this is empirically less crowded than price-level momentum and captures structural frictions.
2. **Introduced volatility-adjusted scaling by using the inverse of a 5-bar return variance to sharpen the signal.** — High-volatility, low-quality trends are penalized, and incorporating a shorter-term variance component increases signal responsiveness, addressing the rigid autocorrelation constraint.

