# Factor `e334764e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ab7dba7b`; explore=`81ec65e2`; inspirations=`70e7d9ce`, `e161f364`

## Why this mutation
This mutation replaces the saturated price-momentum and noisy volume-volatility mechanisms with a robust price-volume interplay signal, specifically using the correlation between returns and turnover to capture liquidity-based anomalies. By applying a 63-day decay to stabilize the signal and logarithmic normalization for liquidity, we address the turnover and decay issues identified in the lineage.

## Insights used
- [mechanism_change][harmful][high]
- [turnover_regularization][fragile][high]
- [signal_decay][harmful][high]
- [threshold_tuning][fragile][medium]

## Concrete changes from the parent
1. **Implemented a price-volume momentum interaction using rolling correlation between log returns and turnover ratio.** — Moving from raw price or volume volatility to a price-volume correlation mechanism captures liquidity-driven trends more reliably while reducing microstructure noise.
2. **Introduced logarithmic normalization for volume and a 63-day decay window for smoothing.** — Logarithmic normalization prevents extreme liquidity spikes from skewing the cross-section, and the longer 63-day window significantly reduces turnover and rank churn.

