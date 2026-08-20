# Factor `83d67d60` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e241f6ae`; explore=`34b7bb08`; inspirations=`94989bd8`, `cfebdee1`

## Why this mutation
The mutation introduces a volatility-adjusted Amihud liquidity factor to capture institutional price impact, addressing the high style_max_corr. It also significantly reduces the smoothing window from 60 to 30 to combat high turnover autocorrelation, while increasing the REGBETA window to 128 to stabilize beta-neutralization as suggested by the insights.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [parameter_mapping]

## Concrete changes from the parent
1. **Introduced Amihud-style liquidity proxy (absolute return / value) normalized by cross-sectional rank.** — This captures the price impact of trading, providing a new dimension of institutional liquidity information that reduces stylistic overlap with simple momentum or volume-only signals.
2. **Reduced DECAYLINEAR window from 60 to 30; increased REGBETA window from 30 to 128.** — Reducing decay improves responsiveness to recent market alpha, while lengthening the beta estimation window prevents noisy residualization in volatile regimes, together addressing the high turnover and instability observed in current metrics.

