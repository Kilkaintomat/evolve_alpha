# Factor `5079436a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`57160801`; explore=`e01d99ff`; inspirations=`88afc093`, `3439c8da`

## Why this mutation
The current strategy suffers from excessive turnover and high correlation to standard momentum/reversal styles. By integrating a Parkinson range-based volatility filter (to suppress lottery/high-vol names) and shifting the liquidity normalization to a more stable rank-based approach, I aim to decouple the signal from noise-induced rank volatility and improve the risk-adjusted performance.

## Insights used
- turnover_optimization
- mechanism_design
- liquidity_normalization

## Concrete changes from the parent
1. **Implemented a Parkinson range volatility filter as a risk-adjusting denominator; specifically replaced volume normalization with a combination of trailing median volume and Parkinson volatility.** — Standard volume normalization is noisy and prone to outliers. Using a range-based volatility metric (high-low) provides a more robust risk-adjustment, filtering out high-volatility names that distort the cross-section.
2. **Shifted to a rank-based liquidity weighting instead of raw volume division; specifically used RANK(TS_MEAN(volume, 60)).** — Ranking liquidity metrics mitigates the influence of extreme volume events which previously drove rank instability and high signal turnover.

