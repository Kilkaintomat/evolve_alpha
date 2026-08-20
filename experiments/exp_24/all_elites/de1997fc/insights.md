# Factor `de1997fc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`62849368`; explore=`1b982cbd`; inspirations=`199b06df`, `89bf3595`

## Why this mutation
This mutation preserves the stable rank-based volume-price interplay from the exploration lineage while replacing the fragile VWAP-deviation with a more robust abnormal turnover component. By conditioning the signal on volume-weighted momentum and reducing sensitivity to volatility regimes, we aim to capture persistent microstructure frictions and improve recency-weighted consistency.

## Insights used
- [strategy_mutation][beneficial][high]: The factor relies solely on close price returns. Introduce turnover/volume ratio (turnover) as a conditioning filter to identify stocks with abnormal volume pressure instead of pure momentum.
- [parameter_tuning][rigid][medium]: The vwap_dev uses a fixed 20-bar std for normalization. This makes the signal sensitive to volatility regimes. Use a decay-weighted rolling standard deviation (DECAYLINEAR) for a more adaptive lookback.
- [strategy_refinement][harmful][medium]: The factor relies on raw TS_CORR(RANK(h), RANK(v)). This is highly sensitive to noise. Use rank-based correlation of returns and volume instead to better align with the beta-residual performance objective.

## Concrete changes from the parent
1. **Replaced static volatility normalization with decay-weighted rolling standard deviation and introduced an abnormal turnover ratio.** — Fixed-window normalization is prone to regime sensitivity; using DECAYLINEAR allows the factor to adapt its volatility scaling to recent market conditions, while abnormal turnover provides a liquidity-based signal independent of price.
2. **Switched from price-high correlation to rank-based return-volume correlation.** — Rank-based correlation of returns and volume is more robust to price outliers and aligns better with the beta-residual performance objective compared to price-level correlation.

