# Factor `30e22fda` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`57160801`; explore=`f0a0d89a`; inspirations=`88afc093`, `ee04f8aa`

## Why this mutation
This model integrates volume-weighted price pressure with a volatility-adjusted mean-reversion filter to replace the high-turnover RSI clone. By combining microstructure-informed signals with a macro-contextual (USDRUB) tilt, we create a more robust mechanism that differentiates from standard reversal clusters.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_diversification][rigid][medium]
- [new_mechanism][beneficial][high]

## Concrete changes from the parent
1. **Implemented volume-weighted price pressure as a proxy for microstructure friction.** — Replacing raw RSI-style returns with VWAP-deviation reduces sensitivity to noise and captures institutional liquidity pressure, which is a structural anomaly rather than a price-level artifact.
2. **Added a macro-conditioning factor using USDRUB volatility to modulate signal intensity.** — Conditioning the factor on FX volatility allows the strategy to dampen signals during periods of high market stress, addressing the 'bearish trap' and improving Sharpe.

