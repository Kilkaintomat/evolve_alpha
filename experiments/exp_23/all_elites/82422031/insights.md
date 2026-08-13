# Factor `82422031` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e143a3de`; explore=`ccdaa1c7`; inspirations=`30496885`, `3e893c46`

## Why this mutation
I am replacing the noisy skewness-based mechanism with a dual-layer price-volume anomaly (VWAP-deviation) conditioned by macro-trend factors to reduce style correlation and improve beta-neutral book performance. The structural shift addresses the low ICIR by balancing responsive microstructure data with macro regime-switching, effectively lowering the turnover regularizer while enhancing predictive power.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_replacement][neutral][high]
- [policy_bias][rigid][medium]

## Concrete changes from the parent
1. **Implemented a microstructure pressure signal derived from the deviation of closing price from VWAP, scaled by relative volume.** — This replaces the noisy, high-turnover skewness metric. Using VWAP-deviation captures short-term mean-reversion tendencies that are less prone to the noise found in higher-order moment calculations.
2. **Added macro-conditioning using a rolling 20-day trend of USDRUB.** — Conditioning the alpha on FX trends creates a structural differentiation from pure momentum, helping to break style correlation and improve performance during macro-regime shifts.
3. **Applied DECAYLINEAR smoothing to the final alpha output.** — This reduces signal jitter and lowers the annual gross turnover, directly addressing the excessive turnover regularizer found in the parent's mechanism.

